from datetime import date

from sqlalchemy.dialects.postgresql import insert

from boe_radar.db.models import Convocatoria
from boe_radar.db.session import SessionLocal
from boe_radar.ingestor.boe_client import fetch_oposiciones_boe
from boe_radar.ingestor.geo_matcher import GeoMatcher
from boe_radar.ingestor.metadata_parser import parse_metadata


def ingest_fecha(fecha: date) -> dict:
    items = fetch_oposiciones_boe(fecha)
    if not items:
        return {"fecha": fecha, "total": 0, "local": 0, "con_municipio": 0}

    with SessionLocal() as db:
        matcher = GeoMatcher.from_db(db)
        rows = []
        locales = 0
        con_municipio = 0

        for item in items:
            geo = matcher.match(item["departamento"], item["titulo"])
            meta = parse_metadata(item["titulo"], item["epigrafe"])

            if geo.ambito == "local":
                locales += 1
            if geo.municipio_codigo:
                con_municipio += 1

            rows.append(
                {
                    "boe_id": item["boe_id"],
                    "fecha_publicacion": item["fecha_publicacion"],
                    "departamento": item["departamento"][:255],
                    "epigrafe": (
                        item["epigrafe"][:255] if item["epigrafe"] else None
                    ),
                    "titulo": item["titulo"],
                    "ambito": geo.ambito,
                    "ccaa_codigo": geo.ccaa_codigo,
                    "provincia_codigo": geo.provincia_codigo,
                    "municipio_codigo": geo.municipio_codigo,
                    "plazas": meta.plazas,
                    "url_pdf": item["url_pdf"][:500],
                    "url_html": item["url_html"][:500],
                }
            )

        stmt = insert(Convocatoria).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["boe_id"],
            set_={
                "titulo": stmt.excluded.titulo,
                "ambito": stmt.excluded.ambito,
                "ccaa_codigo": stmt.excluded.ccaa_codigo,
                "provincia_codigo": stmt.excluded.provincia_codigo,
                "municipio_codigo": stmt.excluded.municipio_codigo,
                "plazas": stmt.excluded.plazas,
                "url_pdf": stmt.excluded.url_pdf,
                "url_html": stmt.excluded.url_html,
            },
        )
        db.execute(stmt)
        db.commit()

    return {
        "fecha": fecha,
        "total": len(rows),
        "local": locales,
        "con_municipio": con_municipio,
    }


if __name__ == "__main__":
    hoy = date.today()
    res = ingest_fecha(hoy)
    print(
        f"Ingesta {res['fecha']}: {res['total']} convocatorias "
        f"({res['local']} locales, {res['con_municipio']} con municipio)"
    )
