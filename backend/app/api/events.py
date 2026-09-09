from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import EventDetection, ThermalDetection, ThermalEvent
from app.schemas.events import EventContextResponse, ThermalEventResponse
from app.services.event_service import _response, event_context, rebuild_events

router = APIRouter(prefix="/api/events", tags=["Thermal events"])

def _event_or_404(db: Session, event_id: str) -> ThermalEvent:
    event = db.scalar(select(ThermalEvent).where(ThermalEvent.event_id == event_id))
    if not event: raise HTTPException(status_code=404, detail="Thermal event not found")
    return event

def _filtered(db: Session, class_: str | None, risk: str | None, state: str | None, start_date: date | None, end_date: date | None, min_confidence: float | None, review_status: str | None) -> list[ThermalEvent]:
    query = select(ThermalEvent)
    if class_: query = query.where(ThermalEvent.latest_classification == class_)
    if risk: query = query.where(ThermalEvent.risk_priority == risk.upper())
    if state: query = query.where(ThermalEvent.state == state)
    if start_date: query = query.where(ThermalEvent.last_seen >= datetime.combine(start_date, datetime.min.time()))
    if end_date: query = query.where(ThermalEvent.first_seen <= datetime.combine(end_date, datetime.max.time()))
    if min_confidence is not None: query = query.where(ThermalEvent.confidence >= min_confidence)
    if review_status: query = query.where(ThermalEvent.review_status == review_status)
    return db.scalars(query.order_by(ThermalEvent.last_seen.desc())).all()

@router.get("", response_model=list[ThermalEventResponse])
def list_events(class_: str | None = Query(None, alias="class"), risk: str | None = None, state: str | None = None, start_date: date | None = None, end_date: date | None = None, min_confidence: float | None = Query(None, ge=0, le=100), review_status: str | None = None, db: Session = Depends(get_db)) -> list[ThermalEventResponse]:
    return [_response(event) for event in _filtered(db, class_, risk, state, start_date, end_date, min_confidence, review_status)]

@router.get("/geojson")
def geojson(class_: str | None = Query(None, alias="class"), risk: str | None = None, state: str | None = None, start_date: date | None = None, end_date: date | None = None, min_confidence: float | None = Query(None, ge=0, le=100), review_status: str | None = None, db: Session = Depends(get_db)) -> dict:
    events = _filtered(db, class_, risk, state, start_date, end_date, min_confidence, review_status)
    return {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [event.centroid_longitude, event.centroid_latitude]}, "properties": _response(event).model_dump(mode="json")} for event in events]}

@router.post("/rebuild")
def rebuild(db: Session = Depends(get_db)) -> dict:
    return {"ok": True, "events_rebuilt": rebuild_events(db), "raw_detections_deleted": 0}

@router.get("/{event_id}", response_model=ThermalEventResponse)
def get_event(event_id: str, db: Session = Depends(get_db)) -> ThermalEventResponse:
    return _response(_event_or_404(db, event_id))

@router.get("/{event_id}/detections")
def detections(event_id: str, db: Session = Depends(get_db)) -> list[dict]:
    event = _event_or_404(db, event_id)
    rows = db.scalars(select(ThermalDetection).join(EventDetection).where(EventDetection.event_id == event.id)).all()
    return [{"detection_id": row.id, "latitude": row.latitude, "longitude": row.longitude, "acq_date": row.acq_date, "acq_time": row.acq_time, "sensor": row.sensor, "frp": row.frp} for row in rows]

@router.get("/{event_id}/context", response_model=EventContextResponse)
def context(event_id: str, db: Session = Depends(get_db)) -> dict:
    return event_context(db, _event_or_404(db, event_id))
