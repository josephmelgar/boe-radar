from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from boe_radar.db.models import Convocatoria
from boe_radar.db.session import get_db
from boe_radar.ingestor.metadata_parser import KEYWORDS_INFORMATICA

router = APIRouter(prefix="/api/convocatorias", tags=["Convocatorias"])


class ConvocatoriaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    boe_id: str
    fecha_publicacion: date
    departamento: str
    epigrafe: str | None
    titulo: str
    ambito: str
    ccaa_codigo: str | None
    provincia_codigo: str | None
    municipio_codigo: str | None
    plazas: int | None
    url_pdf: str
    url_html: str


class ConvocatoriasPage(BaseModel):
    total: int
    page: int
    limit: int
    items: list[ConvocatoriaOut]


@router.get("", response_model=ConvocatoriasPage)
def buscar_convocatorias(
    ccaa: str | None = Query(None, description="Código INE de CCAA"),
    provincia: str | None = Query(None, description="Código INE de provincia"),
    municipio: str | None = Query(None, description="Código INE de municipio"),
    ambito: str | None = Query(
        None, description="estatal, autonomico, local, universidad"
    ),
    q: str | None = Query(
        None, description="Búsqueda de texto en título o departamento"
    ),
    solo_informatica: bool = Query(
        False, description="Filtrar por palabras clave de informática"
    ),
    desde: date | None = Query(None, description="Fecha inicial YYYY-MM-DD"),
    hasta: date | None = Query(None, description="Fecha final YYYY-MM-DD"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    filtros = []
    if ccaa:
        filtros.append(Convocatoria.ccaa_codigo == ccaa)
    if provincia:
        filtros.append(Convocatoria.provincia_codigo == provincia)
    if municipio:
        filtros.append(Convocatoria.municipio_codigo == municipio)
    if ambito:
        filtros.append(Convocatoria.ambito == ambito)
    if desde:
        filtros.append(Convocatoria.fecha_publicacion >= desde)
    if hasta:
        filtros.append(Convocatoria.fecha_publicacion <= hasta)
    if q:
        patron = f"%{q.strip()}%"
        filtros.append(
            or_(
                Convocatoria.titulo.ilike(patron),
                Convocatoria.departamento.ilike(patron),
            )
        )
    if solo_informatica:
        filtros.append(
            or_(
                *[
                    Convocatoria.titulo.ilike(f"%{kw}%")
                    for kw in KEYWORDS_INFORMATICA
                ]
            )
        )

    total = db.scalar(select(func.count(Convocatoria.id)).where(*filtros)) or 0

    stmt = (
        select(Convocatoria)
        .where(*filtros)
        .order_by(Convocatoria.fecha_publicacion.desc(), Convocatoria.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    )
    items = db.scalars(stmt).all()
    return ConvocatoriasPage(total=total, page=page, limit=limit, items=items)


@router.get("/{boe_id}", response_model=ConvocatoriaOut)
def detalle_convocatoria(boe_id: str, db: Session = Depends(get_db)):
    item = db.scalar(select(Convocatoria).where(Convocatoria.boe_id == boe_id))
    if not item:
        raise HTTPException(
            status_code=404, detail="Convocatoria no encontrada"
        )
    return item
