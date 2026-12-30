from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from boe_radar.db.models import ComunidadAutonoma, Municipio, Provincia
from boe_radar.db.session import get_db

router = APIRouter(prefix="/api/geo", tags=["Geografía"])


class ComunidadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo: str
    nombre: str
    slug: str


class ProvinciaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo: str
    ccaa_codigo: str
    nombre: str
    slug: str


class MunicipioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo: str
    provincia_codigo: str
    nombre: str
    slug: str


@router.get("/comunidades", response_model=list[ComunidadOut])
def listar_comunidades(db: Session = Depends(get_db)):
    stmt = select(ComunidadAutonoma).order_by(ComunidadAutonoma.nombre)
    return db.scalars(stmt).all()


@router.get("/provincias", response_model=list[ProvinciaOut])
def listar_provincias(
    ccaa: str | None = Query(
        None, description="Código INE de la Comunidad Autónoma (ej. '01')"
    ),
    db: Session = Depends(get_db),
):
    stmt = select(Provincia).order_by(Provincia.nombre)
    if ccaa:
        stmt = stmt.where(Provincia.ccaa_codigo == ccaa)
    return db.scalars(stmt).all()


@router.get("/municipios", response_model=list[MunicipioOut])
def listar_municipios(
    provincia: str | None = Query(
        None, description="Código INE de provincia (ej. '28')"
    ),
    q: str | None = Query(
        None,
        min_length=2,
        description="Búsqueda parcial por nombre de municipio",
    ),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(Municipio).order_by(Municipio.nombre)
    if provincia:
        stmt = stmt.where(Municipio.provincia_codigo == provincia)
    if q:
        patron = f"%{q.strip()}%"
        stmt = stmt.where(
            Municipio.nombre.ilike(patron)
            | Municipio.nombre_normalizado.ilike(patron)
        )
    return db.scalars(stmt.limit(limit)).all()
