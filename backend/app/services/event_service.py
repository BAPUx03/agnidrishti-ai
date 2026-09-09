"""Derived thermal-event clustering; raw FIRMS detections are never deleted."""
import math
from datetime import datetime, timedelta
from statistics import mean
from uuid import uuid4
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.models import EventDetection, IndustrialFacility, ThermalDetection, ThermalEvent
from app.schemas.events import ThermalEventResponse
from app.services.classification_service import classify
from app.services.feature_engine import calculate_features
from app.services.risk_service import assess_risk


def _time(row: ThermalDetection) -> datetime: return datetime.combine(row.acq_date, row.acq_time)

def _distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth, p1, p2 = 6_371_000, math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return earth * 2 * math.atan2(math.sqrt(h), math.sqrt(1-h))

def _response(event: ThermalEvent) -> ThermalEventResponse:
    return ThermalEventResponse.model_validate(event, from_attributes=True)

def _members(db: Session, event: ThermalEvent) -> list[ThermalDetection]:
    return db.scalars(select(ThermalDetection).join(EventDetection).where(EventDetection.event_id == event.id)).all()

def _refresh(db: Session, event: ThermalEvent) -> None:
    rows = _members(db, event)
    latest = max(rows, key=_time)
    classification, features, risk = classify(db, latest), calculate_features(db, latest), assess_risk(db, latest)
    frps = [row.frp for row in rows if row.frp is not None]
    event.centroid_latitude = mean(row.latitude for row in rows); event.centroid_longitude = mean(row.longitude for row in rows)
    event.first_seen, event.last_seen, event.detection_count = min(map(_time, rows)), max(map(_time, rows)), len(rows)
    event.sensors_involved = sorted({row.sensor for row in rows})
    event.max_frp, event.mean_frp = (max(frps), mean(frps)) if frps else (None, None)
    event.latest_classification, event.confidence = classification.predicted_class, classification.confidence
    event.persistence_score, event.baseline_deviation_score = features.persistence_score, features.baseline_deviation_score
    event.risk_score, event.risk_priority = risk.risk_score, risk.risk_priority
    event.nearest_verified_facility, event.land_cover = latest.nearest_verified_facility_name, latest.land_cover_name
    if latest.nearest_verified_facility_name:
        facility = db.scalar(select(IndustrialFacility).where(IndustrialFacility.name == latest.nearest_verified_facility_name))
        event.state = facility.state if facility else None

def assign_detection(db: Session, detection: ThermalDetection) -> ThermalEvent:
    existing = db.scalar(select(EventDetection).where(EventDetection.detection_id == detection.id))
    if existing:
        _refresh(db, existing.event); db.commit(); return existing.event
    settings, moment = get_settings(), _time(detection)
    window = timedelta(hours=settings.event_cluster_time_window_hours)
    candidates = db.scalars(select(ThermalEvent).where(ThermalEvent.first_seen <= moment + window, ThermalEvent.last_seen >= moment - window)).all()
    matches = [event for event in candidates if _distance(detection.latitude, detection.longitude, event.centroid_latitude, event.centroid_longitude) <= settings.event_cluster_radius_m]
    if matches:
        event = min(matches, key=lambda item: _distance(detection.latitude, detection.longitude, item.centroid_latitude, item.centroid_longitude))
    else:
        event = ThermalEvent(event_id=f"TE-{uuid4().hex[:12].upper()}", centroid_latitude=detection.latitude, centroid_longitude=detection.longitude, first_seen=moment, last_seen=moment, detection_count=0, sensors_involved=[], review_status="new")
        db.add(event); db.flush()
    db.add(EventDetection(event_id=event.id, detection_id=detection.id)); db.flush(); _refresh(db, event); db.commit(); return event

def rebuild_events(db: Session) -> int:
    """Safely rebuild only derived event/mapping rows; FIRMS detections remain untouched."""
    db.execute(delete(EventDetection)); db.execute(delete(ThermalEvent)); db.commit()
    rows = db.scalars(select(ThermalDetection).order_by(ThermalDetection.acq_date, ThermalDetection.acq_time)).all()
    for row in rows: assign_detection(db, row)
    return len(db.scalars(select(ThermalEvent)).all())

def event_context(db: Session, event: ThermalEvent) -> dict:
    rows = sorted(_members(db, event), key=_time, reverse=True)
    latest = rows[0]
    def detail(row: ThermalDetection) -> dict:
        weather = row.weather
        return {"detection_id": row.id, "latitude": row.latitude, "longitude": row.longitude, "acquired": f"{row.acq_date} {row.acq_time}", "sensor": row.sensor, "frp": row.frp, "weather_status": row.weather_status, "weather": {"temperature": weather.temperature_2m, "humidity": weather.relative_humidity_2m, "wind_speed": weather.wind_speed_10m} if weather else None, "osm_status": row.osm_status, "nearest_osm_industrial": row.nearest_industrial_name, "industrial_context_status": row.industrial_context_status, "nearest_verified_facility": row.nearest_verified_facility_name, "worldcover_status": row.worldcover_status, "land_cover": row.land_cover_name, "sentinel_status": row.sentinel_status, "sentinel_product_id": row.sentinel_scene.product_id if row.sentinel_scene else None}
    features, classification, risk = calculate_features(db, latest), classify(db, latest), assess_risk(db, latest)
    return {"event": _response(event), "latest_detection": detail(latest), "detections": [detail(row) for row in rows], "features": features.model_dump(), "classification": classification.model_dump(), "risk_evidence": risk.model_dump(), "context_status": "available"}
