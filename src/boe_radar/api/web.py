import math
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from boe_radar.db.models import (
    ComunidadAutonoma,
    Convocatoria,
    Municipio,
    Provincia,
)
from boe_radar.db.session import get_db
from boe_radar.ingestor.metadata_parser import KEYWORDS_INFORMATICA

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["Web"])

PAGE_SIZE = 20


def _parse_date_opt(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None


def _consultar_convocatorias(
    db: Session,
    ccaa: str | None,
    provincia: str | None,
    municipio: str | None,
    ambito: str | None,
    q: str | None,
    solo_informatica: bool,
    desde: date | None,
    hasta: date | None,
    page: int,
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
    if q and q.strip():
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
    total_pages = max(1, math.ceil(total / PAGE_SIZE))
    page = min(max(1, page), total_pages)

    stmt = (
        select(Convocatoria)
        .where(*filtros)
        .order_by(Convocatoria.fecha_publicacion.desc(), Convocatoria.id.desc())
        .offset((page - 1) * PAGE_SIZE)
        .limit(PAGE_SIZE)
    )
    items = db.scalars(stmt).all()
    return total, total_pages, page, items


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    ccaa: str | None = None,
    provincia: str | None = None,
    municipio: str | None = None,
    ambito: str | None = None,
    q: str = "",
    solo_informatica: bool = False,
    desde: str | None = None,
    hasta: str | None = None,
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    desde_dt = _parse_date_opt(desde)
    hasta_dt = _parse_date_opt(hasta)

    comunidades = db.scalars(
        select(ComunidadAutonoma).order_by(ComunidadAutonoma.nombre)
    ).all()

    provincias = []
    if ccaa:
        provincias = db.scalars(
            select(Provincia)
            .where(Provincia.ccaa_codigo == ccaa)
            .order_by(Provincia.nombre)
        ).all()

    municipios = []
    if provincia:
        municipios = db.scalars(
            select(Municipio)
            .where(Municipio.provincia_codigo == provincia)
            .order_by(Municipio.nombre)
        ).all()

    ultima_fecha = db.scalar(select(func.max(Convocatoria.fecha_publicacion)))
    total, total_pages, page, items = _consultar_convocatorias(
        db,
        ccaa,
        provincia,
        municipio,
        ambito,
        q,
        solo_informatica,
        desde_dt,
        hasta_dt,
        page,
    )

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "comunidades": comunidades,
            "provincias": provincias,
            "municipios": municipios,
            "selected_provincia": provincia,
            "selected_municipio": municipio,
            "ultima_fecha": ultima_fecha,
            "items": items,
            "total": total,
            "page": page,
            "total_pages": total_pages,
            "filtros": {
                "ccaa": ccaa,
                "provincia": provincia,
                "municipio": municipio,
                "ambito": ambito,
                "q": q,
                "solo_informatica": solo_informatica,
                "desde": desde,
                "hasta": hasta,
            },
        },
    )


@router.get("/resultados", response_class=HTMLResponse)
def resultados_htmx(
    request: Request,
    ccaa: str | None = None,
    provincia: str | None = None,
    municipio: str | None = None,
    ambito: str | None = None,
    q: str = "",
    solo_informatica: bool = False,
    desde: str | None = None,
    hasta: str | None = None,
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    desde_dt = _parse_date_opt(desde)
    hasta_dt = _parse_date_opt(hasta)
    total, total_pages, page, items = _consultar_convocatorias(
        db,
        ccaa,
        provincia,
        municipio,
        ambito,
        q,
        solo_informatica,
        desde_dt,
        hasta_dt,
        page,
    )
    return templates.TemplateResponse(
        request,
        "partials/resultados.html",
        {
            "items": items,
            "total": total,
            "page": page,
            "total_pages": total_pages,
        },
    )


@router.get("/geo/provincias-options", response_class=HTMLResponse)
def provincias_options(
    ccaa: str | None = None, db: Session = Depends(get_db)
):
    provincias = []
    if ccaa:
        provincias = db.scalars(
            select(Provincia)
            .where(Provincia.ccaa_codigo == ccaa)
            .order_by(Provincia.nombre)
        ).all()
    return templates.TemplateResponse(
        "partials/provincias_options.html",
        {"request": {}, "provincias": provincias, "selected_provincia": None},
    )


@router.get("/geo/municipios-options", response_class=HTMLResponse)
def municipios_options(
    provincia: str | None = None, db: Session = Depends(get_db)
):
    municipios = []
    if provincia:
        municipios = db.scalars(
            select(Municipio)
            .where(Municipio.provincia_codigo == provincia)
            .order_by(Municipio.nombre)
        ).all()
    return templates.TemplateResponse(
        "partials/municipios_options.html",
        {"request": {}, "municipios": municipios, "selected_municipio": None},
    )
