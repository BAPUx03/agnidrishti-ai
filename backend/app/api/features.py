from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import ThermalDetection
from app.schemas.features import EventFeaturesResponse
from app.services.feature_engine import calculate_features

router = APIRouter(tags=["Feature engine"])


@router.get("/api/firms/hotspots/{detection_id}/features", response_model=EventFeaturesResponse)
def hotspot_features(detection_id: int, db: Session = Depends(get_db)) -> EventFeaturesResponse:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    return calculate_features(db, detection)
