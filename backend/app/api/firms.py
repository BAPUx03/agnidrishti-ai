from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db.models import EventDetection, ThermalDetection
from app.schemas.firms import FirmsResponse
from app.services.firms_service import INDIA_BBOX, STATE_BBOXES, fetch_firms, persist_detections
from app.services.weather_service import enrich_detection as enrich_weather
from app.services.osm_service import enrich_detection as enrich_osm
from app.services.worldcover_service import enrich_detection as enrich_worldcover
from app.services.sentinel_service import enrich_detection as enrich_sentinel
from app.services.industrial_registry_service import enrich_detection as enrich_industrial
from app.services.feature_engine import calculate_features
from app.services.event_service import assign_detection
from sqlalchemy import select

router = APIRouter(prefix="/api/firms", tags=["FIRMS"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/hotspots", response_model=FirmsResponse)
async def get_hotspots(source: str = Query("VIIRS_NOAA20_NRT"), state: str | None = None, bbox: str | None = None, start_date: date | None = None, end_date: date | None = None, db: Session = Depends(get_db)) -> FirmsResponse:
    if start_date and end_date and start_date > end_date:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="start_date must not be after end_date")
    if state and state.lower() not in STATE_BBOXES:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail=f"Unsupported state. Available values: {', '.join(sorted(STATE_BBOXES))}")
    if bbox and (len(bbox.split(",")) != 4 or any(not part.strip() for part in bbox.split(","))):
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="bbox must be west,south,east,north")
    selected_bbox = bbox or (STATE_BBOXES.get(state.lower()) if state else None) or INDIA_BBOX
    records, raw_file, raw_rows = await fetch_firms(source, selected_bbox, days=5)
    if start_date:
        records = [item for item in records if item.acq_date >= start_date]
    if end_date:
        records = [item for item in records if item.acq_date <= end_date]
    # Each normalized record carries its source row in the same API order; rebuild matching rows by identity.
    raw_by_identity = {(float(row["latitude"]), float(row["longitude"]), row["acq_date"], str(row.get("acq_time", "")).zfill(4)): row for row in raw_rows}
    matching_raw = [raw_by_identity[(item.latitude, item.longitude, item.acq_date.isoformat(), item.acq_time.strftime("%H%M"))] for item in records]
    stored, duplicates = persist_detections(db, records, matching_raw)
    enriched_records = []
    for record in records:
        sensor = record.instrument or record.satellite or record.source
        detection = db.scalar(select(ThermalDetection).where(ThermalDetection.latitude == record.latitude, ThermalDetection.longitude == record.longitude, ThermalDetection.acq_date == record.acq_date, ThermalDetection.acq_time == record.acq_time, ThermalDetection.sensor == sensor))
        if detection:
            await enrich_weather(db, detection)
            await enrich_osm(db, detection)
            await enrich_worldcover(db, detection)
            sentinel = await enrich_sentinel(db, detection)
            industrial = await enrich_industrial(db, detection)
            features = calculate_features(db, detection)
            assign_detection(db, detection)
            enriched_records.append(record.model_copy(update={"weather_status": detection.weather_status, "osm_status": detection.osm_status, "nearest_industrial_name": detection.nearest_industrial_name, "nearest_industrial_type": detection.nearest_industrial_type, "nearest_industrial_distance_m": detection.nearest_industrial_distance_m, "worldcover_status": detection.worldcover_status, "land_cover_code": detection.land_cover_code, "land_cover_name": detection.land_cover_name, "is_forest": detection.is_forest, "is_cropland": detection.is_cropland, "is_built_up": detection.is_built_up, "is_water": detection.is_water, "is_natural_vegetation": detection.is_natural_vegetation, "sentinel_status": sentinel.sentinel_status, "sentinel_product_id": sentinel.product_id, "sentinel_acquisition_datetime": sentinel.acquisition_datetime.isoformat() if sentinel.acquisition_datetime else None, "sentinel_cloud_cover": sentinel.cloud_cover, "industrial_context_status": industrial.industrial_status, "nearest_verified_facility_name": industrial.nearest_verified_facility_name, "nearest_verified_facility_type": industrial.nearest_verified_facility_type, "nearest_verified_facility_distance_m": industrial.nearest_verified_facility_distance_m, "facility_source": industrial.facility_source, "facility_verified": industrial.facility_verified, "persistence_score": features.persistence_score, "baseline_deviation_score": features.baseline_deviation_score, "baseline_status": features.baseline_status}))
        else:
            enriched_records.append(record.model_copy(update={"weather_status": "unavailable", "osm_status": "unavailable", "worldcover_status": "unavailable", "sentinel_status": "unavailable", "industrial_context_status": "unavailable", "baseline_status": "insufficient_history"}))
    return FirmsResponse(source=source, bbox=selected_bbox, fetched=len(records), stored=stored, duplicates=duplicates, raw_response_file=raw_file, hotspots=enriched_records)

@router.post("/sync")
async def sync_recent_india(source: str = Query("VIIRS_NOAA20_NRT"), process_limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)) -> dict:
    """Persist recent India FIRMS records and safely derive event clusters for a bounded batch."""
    records, raw_file, raw_rows = await fetch_firms(source, INDIA_BBOX, days=5)
    raw_by_identity = {(float(row["latitude"]), float(row["longitude"]), row["acq_date"], str(row.get("acq_time", "")).zfill(4)): row for row in raw_rows}
    matching_raw = [raw_by_identity[(item.latitude, item.longitude, item.acq_date.isoformat(), item.acq_time.strftime("%H%M"))] for item in records]
    inserted, duplicates = persist_detections(db, records, matching_raw)
    created = updated = failures = 0
    for record in records[:process_limit]:
        sensor = record.instrument or record.satellite or record.source
        detection = db.scalar(select(ThermalDetection).where(ThermalDetection.latitude == record.latitude, ThermalDetection.longitude == record.longitude, ThermalDetection.acq_date == record.acq_date, ThermalDetection.acq_time == record.acq_time, ThermalDetection.sensor == sensor))
        if not detection: failures += 1; continue
        try:
            prior = db.scalar(select(EventDetection).where(EventDetection.detection_id == detection.id))
            assign_detection(db, detection)
            if prior: updated += 1
            else: created += 1
        except Exception:
            db.rollback(); failures += 1
    return {"fetched": len(records), "inserted": inserted, "duplicates": duplicates, "events_created": created, "events_updated": updated, "failures": failures, "processed_for_events": min(len(records), process_limit), "raw_response_file": raw_file}
