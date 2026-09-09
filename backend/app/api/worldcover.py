from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import ThermalDetection
from app.schemas.worldcover import WorldCoverResponse
from app.services.worldcover_service import enrich_detection, sample_worldcover

router = APIRouter(tags=["ESA WorldCover"])


@router.get("/api/worldcover", response_model=WorldCoverResponse)
async def worldcover_at_location(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)) -> WorldCoverResponse:
    return await sample_worldcover(lat, lon)


@router.get("/api/firms/hotspots/{detection_id}/land-cover", response_model=WorldCoverResponse)
async def hotspot_land_cover(detection_id: int, db: Session = Depends(get_db)) -> WorldCoverResponse:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    return await enrich_detection(db, detection)
