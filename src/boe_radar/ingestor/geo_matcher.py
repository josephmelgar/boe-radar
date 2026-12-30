import re
import unicodedata
from dataclasses import dataclass

from rapidfuzz import fuzz, process
from sqlalchemy import select
from sqlalchemy.orm import Session

from boe_radar.db.models import ComunidadAutonoma, Municipio, Provincia

AYTO_RE = re.compile(
    r"(?:Ayuntamiento|Concello|Ajuntament|Udala)\s+"
    r"(?:de\s+|del\s+|d'|de\s+l')?([^(,.;]+?)"
    r"(?:\s*\(([^)]+)\))?(?:,|\.|;|$)",
    re.IGNORECASE,
)
DIPU_RE = re.compile(
    r"(?:Diputación\s+(?:Provincial|Foral)\s+de|"
    r"Cabildo\s+Insular\s+de|"
    r"Consell\s+Insular\s+de)\s+"
    r"([^(,.;]+?)(?:\s*\(([^)]+)\))?(?:,|\.|;|$)",
    re.IGNORECASE,
)
PAREN_RE = re.compile(r"\(([^)]+)\)")


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9\s]", " ", texto.lower())
    return re.sub(r"\s+", " ", texto).strip()


def generar_variantes_ine(nombre_ine: str) -> set[str]:
    variantes = set()
    for parte in nombre_ine.split("/"):
        parte = parte.strip()
        variantes.add(normalizar(parte))
        if "," in parte:
            base, articulo = [p.strip() for p in parte.split(",", 1)]
            variantes.add(normalizar(f"{articulo} {base}"))
    return variantes


@dataclass
class GeoMatch:
    ccaa_codigo: str | None = None
    provincia_codigo: str | None = None
    municipio_codigo: str | None = None
    ambito: str = "estatal"


class GeoMatcher:
    def __init__(
        self,
        ccaa: list[tuple[str, str]],
        provincias: list[tuple[str, str, str]],
        municipios: list[tuple[str, str, str]],
    ) -> None:
        # ccaa: [(codigo, nombre)]
        # provincias: [(codigo, ccaa_codigo, nombre)]
        # municipios: [(codigo, provincia_codigo, nombre)]
        self.prov_to_ccaa: dict[str, str] = {}
        self.prov_variantes: dict[str, str] = {}
        for cod, ccaa_cod, nombre in provincias:
            self.prov_to_ccaa[cod] = ccaa_cod
            for var in generar_variantes_ine(nombre):
                self.prov_variantes[var] = cod

        self.ccaa_variantes: dict[str, str] = {}
        for cod, nombre in ccaa:
            for var in generar_variantes_ine(nombre):
                self.ccaa_variantes[var] = cod

        # Índice global y por provincia: {prov_cod: {variante_norm: muni_cod}}
        self.muni_por_prov: dict[str, dict[str, str]] = {}
        self.muni_global: dict[str, list[tuple[str, str]]] = {}
        for cod, prov_cod, nombre in municipios:
            por_prov = self.muni_por_prov.setdefault(prov_cod, {})
            for var in generar_variantes_ine(nombre):
                por_prov[var] = cod
                self.muni_global.setdefault(var, []).append((cod, prov_cod))

    @classmethod
    def from_db(cls, db: Session) -> "GeoMatcher":
        ccaa = db.execute(
            select(ComunidadAutonoma.codigo, ComunidadAutonoma.nombre)
        ).all()
        provincias = db.execute(
            select(
                Provincia.codigo, Provincia.ccaa_codigo, Provincia.nombre
            )
        ).all()
        municipios = db.execute(
            select(
                Municipio.codigo, Municipio.provincia_codigo, Municipio.nombre
            )
        ).all()
        return cls(ccaa=ccaa, provincias=provincias, municipios=municipios)

    def _detectar_provincia(self, texto: str) -> str | None:
        # Buscar en paréntesis de derecha a izquierda (ej: "... (Asturias)")
        for candidato in reversed(PAREN_RE.findall(texto)):
            norm = normalizar(candidato)
            if norm in self.prov_variantes:
                return self.prov_variantes[norm]
        return None

    def match(self, departamento: str, titulo: str) -> GeoMatch:
        depto_norm = normalizar(departamento)
        if "universidad" in depto_norm:
            ambito = "universidad"
        elif depto_norm == "administracion local":
            ambito = "local"
        elif depto_norm.startswith(
            (
                "comunidad",
                "region",
                "principado",
                "generalitat",
                "junta",
                "xunta",
            )
        ):
            ambito = "autonomico"
        else:
            ambito = "estatal"

        prov_cod = self._detectar_provincia(titulo)

        # 1. Intentar match de Ayuntamiento / Concello / Ajuntament / Udala
        ayto = AYTO_RE.search(titulo)
        if ayto:
            nombre_muni = normalizar(ayto.group(1))
            if not prov_cod and ayto.group(2):
                prov_cod = self.prov_variantes.get(normalizar(ayto.group(2)))

            if prov_cod and prov_cod in self.muni_por_prov:
                candidatos = self.muni_por_prov[prov_cod]
                if nombre_muni in candidatos:
                    return GeoMatch(
                        ccaa_codigo=self.prov_to_ccaa[prov_cod],
                        provincia_codigo=prov_cod,
                        municipio_codigo=candidatos[nombre_muni],
                        ambito="local",
                    )

                # Fuzzy restringido a la provincia con umbral >= 90
                best = process.extractOne(
                    nombre_muni,
                    candidatos.keys(),
                    scorer=fuzz.ratio,
                    score_cutoff=90,
                )
                if best:
                    return GeoMatch(
                        ccaa_codigo=self.prov_to_ccaa[prov_cod],
                        provincia_codigo=prov_cod,
                        municipio_codigo=candidatos[best[0]],
                        ambito="local",
                    )
            elif nombre_muni in self.muni_global:
                # Si no hay provincia entre paréntesis, solo asignar si el nombre no es ambiguo
                hits = self.muni_global[nombre_muni]
                if len(hits) == 1:
                    muni_cod, p_cod = hits[0]
                    return GeoMatch(
                        ccaa_codigo=self.prov_to_ccaa[p_cod],
                        provincia_codigo=p_cod,
                        municipio_codigo=muni_cod,
                        ambito="local",
                    )

        # 2. Diputaciones, Cabildos o Consells (nivel provincial)
        dipu = DIPU_RE.search(titulo)
        if dipu:
            p_norm = normalizar(dipu.group(1))
            p_cod = self.prov_variantes.get(p_norm) or prov_cod
            if p_cod:
                return GeoMatch(
                    ccaa_codigo=self.prov_to_ccaa[p_cod],
                    provincia_codigo=p_cod,
                    ambito="local",
                )

        # 3. Si al menos detectamos provincia
        if prov_cod:
            return GeoMatch(
                ccaa_codigo=self.prov_to_ccaa[prov_cod],
                provincia_codigo=prov_cod,
                ambito=ambito,
            )

        # 4. Intentar detectar CCAA por nombre de departamento (ámbito autonómico)
        for var, ccaa_cod in self.ccaa_variantes.items():
            if var and var in depto_norm:
                return GeoMatch(ccaa_codigo=ccaa_cod, ambito="autonomico")

        return GeoMatch(ambito=ambito)
