from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from boe_radar.config import settings

# Desactivar prepared statements cuando se usa el pooler de Supabase (PgBouncer)
connect_args: dict = {"connect_timeout": 10}
if "pooler.supabase.com" in settings.database_url or ":6543" in settings.database_url:
    connect_args["prepare_threshold"] = None

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,   # Comprueba si la conexión sigue viva antes de usarla
    pool_recycle=300,     # Recicla conexiones cada 5 min antes de que Supabase las corte
    pool_size=5,          # Base conservadora para el plan gratuito de Render + Supabase
    max_overflow=5,       # Pico máximo de 10 conexiones simultáneas
    pool_timeout=30,      # Falla rápido si el pool se satura en vez de quedar colgado
    connect_args=connect_args,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
