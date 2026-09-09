from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.core.config import get_settings
from app.db.models import ThermalDetection
from app.schemas.osm import OsmContextResponse
from app.services.osm_service import enrich_detection, get_industrial_context
from app.services.worldcover_service import enrich_detection as enrich_worldcover
from app.services.sentinel_service import enrich_detection as enrich_sentinel
from app.services.industrial_registry_service import enrich_detection as enrich_industrial
from app.services.feature_engine import calculate_features
from app.services.classification_service import classify
from app.services.risk_service import assess_risk

router = APIRouter(tags=["OSM context"])


@router.get("/api/osm/context", response_model=OsmContextResponse)
async def osm_context(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180), radius: int | None = Query(None, ge=100, le=20_000), db: Session = Depends(get_db)) -> OsmContextResponse:
    return await get_industrial_context(db, lat, lon, radius or get_settings().osm_context_radius_m)


@router.get("/api/firms/hotspots/{detection_id}/context", response_model=OsmContextResponse)
async def hotspot_context(detection_id: int, db: Session = Depends(get_db)) -> OsmContextResponse:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    context = await enrich_detection(db, detection)
    land_cover = await enrich_worldcover(db, detection)
    sentinel = await enrich_sentinel(db, detection)
    industrial = await enrich_industrial(db, detection)
    features = calculate_features(db, detection)
    classification = classify(db, detection)
    risk = assess_risk(db, detection)
    return context.model_copy(update={"worldcover_status": land_cover.worldcover_status, "land_cover_code": land_cover.land_cover_code, "land_cover_name": land_cover.land_cover_name, "tile_name": land_cover.tile_name, "is_forest": land_cover.is_forest, "is_cropland": land_cover.is_cropland, "is_built_up": land_cover.is_built_up, "is_water": land_cover.is_water, "is_natural_vegetation": land_cover.is_natural_vegetation, "sentinel_status": sentinel.sentinel_status, "sentinel_product_id": sentinel.product_id, "sentinel_acquisition_datetime": sentinel.acquisition_datetime.isoformat() if sentinel.acquisition_datetime else None, "sentinel_cloud_cover": sentinel.cloud_cover, "sentinel_stac_item_url": sentinel.stac_item_url, "industrial_context_status": industrial.industrial_status, "nearest_verified_facility_name": industrial.nearest_verified_facility_name, "nearest_verified_facility_type": industrial.nearest_verified_facility_type, "nearest_verified_facility_distance_m": industrial.nearest_verified_facility_distance_m, "facility_source": industrial.facility_source, "facility_verified": industrial.facility_verified, "persistence_score": features.persistence_score, "baseline_deviation_score": features.baseline_deviation_score, "baseline_status": features.baseline_status, "feature_values": features.feature_values, "feature_reasons": features.feature_reasons, "predicted_class": classification.predicted_class, "classification_confidence": classification.confidence, "class_scores": classification.class_scores, "classification_reason_codes": classification.reason_codes, "risk_score": risk.risk_score, "risk_priority": risk.risk_priority, "risk_reasons": risk.risk_reasons, "evidence_summary": risk.evidence_summary, "recommended_review_action": risk.recommended_review_action, "missing_context_sources": risk.missing_context_sources})
