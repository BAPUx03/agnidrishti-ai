from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import ThermalDetection
from app.schemas.classification import ClassificationResponse
from app.services.classification_service import classify

router = APIRouter(tags=["Classification"])


@router.get("/api/firms/hotspots/{detection_id}/classification", response_model=ClassificationResponse)
def hotspot_classification(detection_id: int, db: Session = Depends(get_db)) -> ClassificationResponse:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    return classify(db, detection)
