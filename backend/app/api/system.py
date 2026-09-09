from fastapi import APIRouter
from sqlalchemy import text
from app.core.config import get_settings
from app.db.session import engine

router = APIRouter(tags=["System"])

@router.get("/api/system/data-sources")
def data_sources() -> dict:
    settings = get_settings()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            last_sync = connection.execute(text("SELECT max(fetched_at) FROM thermal_detections")).scalar()
        database = "available"
    except Exception:
        database, last_sync = "unavailable", None
    sources = {"NASA FIRMS": "configured" if settings.firms_map_key else "configuration_required", "Open-Meteo": "available", "OSM Overpass": "configured" if settings.osm_overpass_url else "configuration_required", "ESA WorldCover": "available", "Sentinel-2 STAC": "configured" if settings.sentinel_stac_url else "configuration_required", "Industrial Registry": "available", "Database": database}
    errors = {name: "Set FIRMS_MAP_KEY in .env" if name == "NASA FIRMS" and status == "configuration_required" else "Database connection failed or migrations were not applied" if name == "Database" and status == "unavailable" else None for name, status in sources.items()}
    return {"sources": sources, "last_successful_sync": last_sync.isoformat() if last_sync else None, "errors": errors}
