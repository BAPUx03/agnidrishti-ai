from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import ThermalDetection
from app.schemas.risk import RiskResponse
from app.services.risk_service import assess_risk

router = APIRouter(tags=["Risk"])


def _detection_or_404(db: Session, detection_id: int) -> ThermalDetection:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    return detection


@router.get("/api/firms/hotspots/{detection_id}/risk", response_model=RiskResponse)
def hotspot_risk(detection_id: int, db: Session = Depends(get_db)) -> RiskResponse:
    return assess_risk(db, _detection_or_404(db, detection_id))


@router.get("/api/firms/hotspots/{detection_id}/evidence", response_model=RiskResponse)
def hotspot_evidence(detection_id: int, db: Session = Depends(get_db)) -> RiskResponse:
    return assess_risk(db, _detection_or_404(db, detection_id))
