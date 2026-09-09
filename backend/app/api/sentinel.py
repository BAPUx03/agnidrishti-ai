from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.core.config import get_settings
from app.db.models import ThermalDetection
from app.schemas.sentinel import SentinelResponse
from app.services.sentinel_service import enrich_detection, search_scene

router = APIRouter(tags=["Sentinel-2"])


@router.get("/api/sentinel/search", response_model=SentinelResponse)
async def sentinel_search(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180), date_: date = Query(..., alias="date"), radius: int | None = Query(None, ge=2000, le=5000), db: Session = Depends(get_db)) -> SentinelResponse:
    return await search_scene(db, lat, lon, date_, radius or get_settings().sentinel_aoi_radius_m)


@router.get("/api/firms/hotspots/{detection_id}/satellite", response_model=SentinelResponse)
async def hotspot_satellite(detection_id: int, db: Session = Depends(get_db)) -> SentinelResponse:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    return await enrich_detection(db, detection)
