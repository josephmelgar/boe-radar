import re
from dataclasses import dataclass

PLAZAS_NUM_RE = re.compile(r"\b(\d{1,4})\s+plazas?\b", re.IGNORECASE)

NUMEROS_TEXTO = {
    "una": 1,
    "un": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
}

PLAZAS_TEXTO_RE = re.compile(
    r"\b(" + "|".join(NUMEROS_TEXTO.keys()) + r")\s+plazas?\b",
    re.IGNORECASE,
)

KEYWORDS_INFORMATICA = (
    "informatica",
    "informática",
    "sistemas y aplicaciones",
    "tecnologias de la informacion",
    "tecnologías de la información",
    "auxiliar de informatica",
    "auxiliar de informática",
    "desarrollo",
    "programador",
)


@dataclass
class MetadataConvocatoria:
    plazas: int | None = None
    es_informatica: bool = False


def extraer_plazas(titulo: str) -> int | None:
    match_num = PLAZAS_NUM_RE.search(titulo)
    if match_num:
        return int(match_num.group(1))

    match_txt = PLAZAS_TEXTO_RE.search(titulo)
    if match_txt:
        return NUMEROS_TEXTO.get(match_txt.group(1).lower())

    return None


def es_perfil_informatica(titulo: str, epigrafe: str | None = None) -> bool:
    texto = f"{titulo} {epigrafe or ''}".lower()
    return any(kw in texto for kw in KEYWORDS_INFORMATICA)


def parse_metadata(
    titulo: str, epigrafe: str | None = None
) -> MetadataConvocatoria:
    return MetadataConvocatoria(
        plazas=extraer_plazas(titulo),
        es_informatica=es_perfil_informatica(titulo, epigrafe),
    )
