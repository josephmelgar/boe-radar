from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from boe_radar.api.convocatorias import router as convocatorias_router
from boe_radar.api.geo import router as geo_router
from boe_radar.api.web import router as web_router
from boe_radar.db.session import get_db

app = FastAPI(
    title="BOE-Radar API",
    description="Buscador georreferenciado de oposiciones y empleo público del BOE",
    version="0.1.0",
)

app.include_router(web_router)
app.include_router(convocatorias_router)
app.include_router(geo_router)


@app.get("/health", tags=["Sistema"])
def healthcheck(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "db": "connected"}

