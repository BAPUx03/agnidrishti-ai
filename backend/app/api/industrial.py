from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import IndustrialFacility, ThermalDetection
from app.schemas.industrial import IndustrialFacilityResponse, IndustrialNearestResponse
from app.services.industrial_registry_service import enrich_detection, import_official_registry, nearest_facility

router = APIRouter(tags=["Industrial registry"])


@router.get("/api/industrial/facilities", response_model=list[IndustrialFacilityResponse])
def facilities(limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)) -> list[IndustrialFacilityResponse]:
    import_official_registry(db)
    return [IndustrialFacilityResponse.model_validate(row, from_attributes=True) for row in db.scalars(select(IndustrialFacility).order_by(IndustrialFacility.verified.desc(), IndustrialFacility.name).limit(limit)).all()]


@router.get("/api/industrial/nearest", response_model=IndustrialNearestResponse)
async def nearest(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180), radius: int = Query(10_000, ge=100, le=50_000), db: Session = Depends(get_db)) -> IndustrialNearestResponse:
    return await nearest_facility(db, lat, lon, radius)


@router.get("/api/firms/hotspots/{detection_id}/industrial-context", response_model=IndustrialNearestResponse)
async def hotspot_industrial_context(detection_id: int, db: Session = Depends(get_db)) -> IndustrialNearestResponse:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    return await enrich_detection(db, detection)
