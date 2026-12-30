# BOE-Radar

Buscador web georreferenciado de oposiciones y convocatorias de empleo público publicadas en la **Sección II.B** del Boletín Oficial del Estado (BOE).

La aplicación automatiza la descarga diaria del sumario oficial del BOE, extrae metadatos relevantes (ámbito, plazas y perfiles TIC/Informática) y cruza las convocatorias locales contra el catálogo oficial de municipios del INE para permitir búsquedas rápidas por **Comunidad Autónoma, provincia, municipio y rango de fechas**.

🌐 **Demo en producción:** [https://boe-radar.onrender.com/](https://boe-radar.onrender.com/)  
📖 **Documentación interactiva (Swagger):** [https://boe-radar.onrender.com/docs](https://boe-radar.onrender.com/docs)

> *Nota: El servicio web está alojado en el plan gratuito de Render; si lleva un tiempo inactivo, la primera petición puede tardar ~30–50 segundos en despertar.*

---

## Características principales

- **Ingesta diaria automatizada (ETL):** Descarga la Sección `2B` (*Oposiciones y concursos*) desde la API oficial de Datos Abiertos del BOE y realiza una carga idempotente (`UPSERT` por `boe_id`).
- **Normalización y emparejamiento geográfico:** Cruza títulos y organismos convocantes contra el catálogo oficial del INE (**19 CCAA/ciudades autónomas, 52 provincias y 8.132 municipios**) mediante expresiones regulares, normalización Unicode (tildes, artículos pospuestos y nombres cooficiales) y coincidencia difusa (`rapidfuzz`) acotada por provincia.
- **Buscador web dinámico:** Interfaz con **Jinja2 + HTMX + Tailwind CSS** con selectores geográficos en cascada, filtro rápido por **Mes/Año** o rango **Desde/Hasta**, filtro específico de **Informática / TIC**, paginación e historial sincronizado con la URL (`hx-push-url`).
- **API REST documentada:** Endpoints tipados en FastAPI con documentación OpenAPI automática en `/docs`.
- **Automatización sin servidor propio:** Cron diario en **GitHub Actions** programado a las 08:00 UTC (09:00 CET).

---

## Stack técnico

- **Lenguaje y gestor de paquetes:** Python + `uv`
- **Backend y API:** FastAPI, Pydantic v2, Uvicorn
- **Frontend:** Jinja2, HTMX, Tailwind CSS
- **Base de datos y migraciones:** PostgreSQL 16 (Docker en local / Supabase en producción), SQLAlchemy 2.0, Alembic, `psycopg`
- **ETL y matching:** `httpx`, `unicodedata`, `re`, `rapidfuzz`
- **Testing y automatización:** `pytest`, `ruff`, GitHub Actions

---

## Estructura del proyecto

```text
boe-radar/
├── .github/workflows/
│   └── ingesta_diaria.yml          # Cron diario de actualización del BOE
├── alembic/                        # Migraciones de esquema (Alembic)
├── data/
│   └── ine_municipios.csv          # Catálogo oficial de municipios del INE
├── scripts/
│   ├── seed_ine.py                 # Carga inicial de CCAA, provincias y municipios
│   └── backfill.py                 # Ingesta histórica de los últimos N días
├── src/
│   └── boe_radar/
│       ├── main.py                 # Entrada principal de FastAPI
│       ├── config.py               # Configuración con pydantic-settings (.env)
│       ├── db/
│       │   ├── session.py          # Motor y sesión SQLAlchemy 2.0
│       │   └── models.py           # Modelos relacionales e índices
│       ├── api/
│       │   ├── web.py              # Vistas HTML y parciales HTMX
│       │   ├── convocatorias.py    # API REST de búsqueda y detalle
│       │   └── geo.py              # API REST de CCAA, provincias y municipios
│       ├── ingestor/
│       │   ├── boe_client.py       # Cliente HTTP para la API del BOE
│       │   ├── geo_matcher.py      # Motor de cruce geográfico con el INE
│       │   ├── metadata_parser.py  # Extracción de plazas y perfil TIC
│       │   └── pipeline.py         # Orquestación diaria (UPSERT)
│       └── templates/              # Plantillas Jinja2 y parciales HTMX
├── tests/
│   └── test_geo_matcher.py         # Tests unitarios de emparejamiento geográfico
├── docker-compose.yml              # PostgreSQL 16 para desarrollo local
└── pyproject.toml
```

