from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ComunidadAutonoma(Base):
    __tablename__ = "comunidades_autonomas"

    codigo: Mapped[str] = mapped_column(String(2), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)


class Provincia(Base):
    __tablename__ = "provincias"

    codigo: Mapped[str] = mapped_column(String(2), primary_key=True)
    ccaa_codigo: Mapped[str] = mapped_column(
        ForeignKey("comunidades_autonomas.codigo"), index=True
    )
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    nombre_normalizado: Mapped[str] = mapped_column(String(100), index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)


class Municipio(Base):
    __tablename__ = "municipios"

    codigo: Mapped[str] = mapped_column(String(5), primary_key=True)
    provincia_codigo: Mapped[str] = mapped_column(
        ForeignKey("provincias.codigo"), index=True
    )
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    nombre_normalizado: Mapped[str] = mapped_column(String(150), index=True)
    slug: Mapped[str] = mapped_column(String(150), index=True)

    provincia: Mapped["Provincia"] = relationship()


class Convocatoria(Base):
    __tablename__ = "convocatorias"

    id: Mapped[int] = mapped_column(primary_key=True)
    boe_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    fecha_publicacion: Mapped[date] = mapped_column(Date, index=True)
    departamento: Mapped[str] = mapped_column(String(255))
    epigrafe: Mapped[str | None] = mapped_column(String(255))
    titulo: Mapped[str] = mapped_column(Text)
    ambito: Mapped[str] = mapped_column(String(32), index=True)
    # estatal, autonomico, local, universidad
    ccaa_codigo: Mapped[str | None] = mapped_column(
        ForeignKey("comunidades_autonomas.codigo"), index=True
    )
    provincia_codigo: Mapped[str | None] = mapped_column(
        ForeignKey("provincias.codigo"), index=True
    )
    municipio_codigo: Mapped[str | None] = mapped_column(
        ForeignKey("municipios.codigo"), index=True
    )
    plazas: Mapped[int | None] = mapped_column(Integer)
    url_pdf: Mapped[str] = mapped_column(String(500))
    url_html: Mapped[str] = mapped_column(String(500))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    __table_args__ = (
        Index(
            "ix_conv_geo_fecha",
            "ccaa_codigo",
            "provincia_codigo",
            "municipio_codigo",
            "fecha_publicacion",
        ),
    )
