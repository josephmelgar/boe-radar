import csv
import re
import unicodedata
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

from boe_radar.db.models import ComunidadAutonoma, Municipio, Provincia
from boe_radar.db.session import SessionLocal

CSV_PATH = Path("data/ine_municipios.csv")

CCAA_INE = {
    "01": "Andalucía",
    "02": "Aragón",
    "03": "Asturias, Principado de",
    "04": "Balears, Illes",
    "05": "Canarias",
    "06": "Cantabria",
    "07": "Castilla y León",
    "08": "Castilla-La Mancha",
    "09": "Cataluña",
    "10": "Comunitat Valenciana",
    "11": "Extremadura",
    "12": "Galicia",
    "13": "Madrid, Comunidad de",
    "14": "Murcia, Región de",
    "15": "Navarra, Comunidad Foral de",
    "16": "País Vasco",
    "17": "Rioja, La",
    "18": "Ceuta",
    "19": "Melilla",
}

PROVINCIAS_INE = {
    "01": ("16", "Araba/Álava"),
    "02": ("08", "Albacete"),
    "03": ("10", "Alicante/Alacant"),
    "04": ("01", "Almería"),
    "05": ("07", "Ávila"),
    "06": ("11", "Badajoz"),
    "07": ("04", "Balears, Illes"),
    "08": ("09", "Barcelona"),
    "09": ("07", "Burgos"),
    "10": ("11", "Cáceres"),
    "11": ("01", "Cádiz"),
    "12": ("10", "Castellón/Castelló"),
    "13": ("08", "Ciudad Real"),
    "14": ("01", "Córdoba"),
    "15": ("12", "Coruña, A"),
    "16": ("08", "Cuenca"),
    "17": ("09", "Girona"),
    "18": ("01", "Granada"),
    "19": ("08", "Guadalajara"),
    "20": ("16", "Gipuzkoa"),
    "21": ("01", "Huelva"),
    "22": ("02", "Huesca"),
    "23": ("01", "Jaén"),
    "24": ("07", "León"),
    "25": ("09", "Lleida"),
    "26": ("17", "Rioja, La"),
    "27": ("12", "Lugo"),
    "28": ("13", "Madrid"),
    "29": ("01", "Málaga"),
    "30": ("14", "Murcia"),
    "31": ("15", "Navarra"),
    "32": ("12", "Ourense"),
    "33": ("03", "Asturias"),
    "34": ("07", "Palencia"),
    "35": ("05", "Palmas, Las"),
    "36": ("12", "Pontevedra"),
    "37": ("07", "Salamanca"),
    "38": ("05", "Santa Cruz de Tenerife"),
    "39": ("06", "Cantabria"),
    "40": ("07", "Segovia"),
    "41": ("01", "Sevilla"),
    "42": ("07", "Soria"),
    "43": ("09", "Tarragona"),
    "44": ("02", "Teruel"),
    "45": ("08", "Toledo"),
    "46": ("10", "Valencia/València"),
    "47": ("07", "Valladolid"),
    "48": ("16", "Bizkaia"),
    "49": ("07", "Zamora"),
    "50": ("02", "Zaragoza"),
    "51": ("18", "Ceuta"),
    "52": ("19", "Melilla"),
}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9\s]", " ", texto.lower())
    return re.sub(r"\s+", " ", texto).strip()


def slugify(texto: str) -> str:
    return normalizar(texto).replace(" ", "-")


def seed() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"No se encuentra {CSV_PATH}. Descarga el catálogo del INE y guárdalo ahí."
        )

    ccaa_rows = [
        {"codigo": cod, "nombre": nombre, "slug": slugify(nombre)}
        for cod, nombre in CCAA_INE.items()
    ]

    prov_rows = [
        {
            "codigo": cod,
            "ccaa_codigo": ccaa_cod,
            "nombre": nombre,
            "nombre_normalizado": normalizar(nombre),
            "slug": slugify(nombre),
        }
        for cod, (ccaa_cod, nombre) in PROVINCIAS_INE.items()
    ]

    # Detectar delimitador automáticamente (; o ,) y limpiar BOM si viene de Excel
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048)
        f.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;")
        reader = csv.DictReader(f, dialect=dialect)

        muni_rows = []
        for row in reader:
            raw_cpro = (row.get("CPRO") or "").strip()
            raw_cmun = (row.get("CMUN") or "").strip()
            nombre = (row.get("NOMBRE") or "").strip()
            if not raw_cpro or not raw_cmun or not nombre:
                continue

            cpro = raw_cpro.zfill(2)
            cmun = raw_cmun.zfill(3)
            codigo_ine = f"{cpro}{cmun}"
            muni_rows.append(
                {
                    "codigo": codigo_ine,
                    "provincia_codigo": cpro,
                    "nombre": nombre,
                    "nombre_normalizado": normalizar(nombre),
                    "slug": slugify(nombre),
                }
            )

    with SessionLocal() as db:
        db.execute(
            insert(ComunidadAutonoma)
            .values(ccaa_rows)
            .on_conflict_do_nothing(index_elements=["codigo"])
        )
        db.execute(
            insert(Provincia)
            .values(prov_rows)
            .on_conflict_do_nothing(index_elements=["codigo"])
        )
        db.execute(
            insert(Municipio)
            .values(muni_rows)
            .on_conflict_do_nothing(index_elements=["codigo"])
        )
        db.commit()

    print(
        f"Seed completado: {len(ccaa_rows)} CCAA, "
        f"{len(prov_rows)} provincias, {len(muni_rows)} municipios."
    )


if __name__ == "__main__":
    seed()
