"""Explainable two-stage, deterministic classification. No ML performance is implied."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.models import Classification, ThermalDetection
from app.schemas.classification import ClassificationResponse
from app.services.feature_engine import calculate_features

CLASSES = ("industrial_fire", "persistent_industrial_heat", "mining_static_heat", "agricultural_burning", "forest_wildfire", "uncertain")


def _response(row: Classification, evidence: dict) -> ClassificationResponse:
    return ClassificationResponse(detection_id=row.detection_id, predicted_class=row.predicted_class, confidence=row.confidence, class_scores={key: float(value) for key, value in row.class_scores_json.items()}, reason_codes=row.reason_codes_json, evidence_summary=evidence, model_type=row.model_type, model_version=row.model_version, created_at=row.created_at)


def classify(db: Session, detection: ThermalDetection) -> ClassificationResponse:
    feature = calculate_features(db, detection)
    values = feature.feature_values
    thermal, spatial, weather = values["thermal"], values["spatial"], values["weather"]
    persistence, baseline = feature.persistence_score, feature.baseline_deviation_score
    settings = get_settings()
    verified_nearby = bool(spatial["verified_facility_nearby"])
    low_industry = not verified_nearby
    transient = persistence <= settings.classification_transient_score
    persistent = persistence >= settings.classification_persistent_score
    high_baseline = baseline is not None and baseline >= settings.classification_high_baseline_score
    low_baseline = baseline is not None and baseline < settings.classification_high_baseline_score
    scores = {name: 0.0 for name in CLASSES}
    reasons = {name: [] for name in CLASSES}
    # Stage 1 evidence (transient vs persistent) is explicitly re-used in stage 2 classes.
    if verified_nearby:
        scores["industrial_fire"] += 40; reasons["industrial_fire"].append("VERIFIED_FACILITY_NEARBY:+40")
        scores["persistent_industrial_heat"] += 45; reasons["persistent_industrial_heat"].append("VERIFIED_FACILITY_NEARBY:+45")
    if transient:
        scores["industrial_fire"] += 20; reasons["industrial_fire"].append("TRANSIENT_THERMAL_SOURCE:+20")
        scores["agricultural_burning"] += 20; reasons["agricultural_burning"].append("TRANSIENT_THERMAL_SOURCE:+20")
        scores["forest_wildfire"] += 15; reasons["forest_wildfire"].append("TRANSIENT_THERMAL_SOURCE:+15")
    if persistent:
        scores["persistent_industrial_heat"] += 35; reasons["persistent_industrial_heat"].append("PERSISTENT_THERMAL_SOURCE:+35")
        scores["mining_static_heat"] += 25; reasons["mining_static_heat"].append("PERSISTENT_THERMAL_SOURCE:+25")
    if high_baseline:
        scores["industrial_fire"] += 25; reasons["industrial_fire"].append("HIGH_FRP_BASELINE_DEVIATION:+25")
    if low_baseline:
        scores["persistent_industrial_heat"] += 10; reasons["persistent_industrial_heat"].append("STABLE_FRP_BASELINE:+10")
    if thermal["frp"] is not None and thermal["frp"] >= 20:
        scores["industrial_fire"] += 10; reasons["industrial_fire"].append("ELEVATED_FRP:+10")
    if spatial["mining_context"]:
        scores["mining_static_heat"] += 50; reasons["mining_static_heat"].append("OSM_MINING_CONTEXT:+50")
    if spatial["is_cropland"]:
        scores["agricultural_burning"] += 45; reasons["agricultural_burning"].append("WORLDCOVER_CROPLAND:+45")
    if spatial["is_forest"]:
        scores["forest_wildfire"] += 50; reasons["forest_wildfire"].append("WORLDCOVER_TREE_COVER:+50")
    if low_industry:
        scores["agricultural_burning"] += 20; reasons["agricultural_burning"].append("NO_VERIFIED_FACILITY_NEARBY:+20")
        scores["forest_wildfire"] += 25; reasons["forest_wildfire"].append("NO_VERIFIED_FACILITY_NEARBY:+25")
    if weather["precipitation"] is not None and weather["precipitation"] <= 1:
        scores["agricultural_burning"] += 5; reasons["agricultural_burning"].append("LOW_PRECIPITATION:+5")
        scores["forest_wildfire"] += 5; reasons["forest_wildfire"].append("LOW_PRECIPITATION:+5")
    scores = {key: round(min(100, value), 2) for key, value in scores.items()}
    candidates = {key: value for key, value in scores.items() if key != "uncertain"}
    ordered = sorted(candidates.items(), key=lambda pair: pair[1], reverse=True)
    top_class, top_score = ordered[0]
    margin = top_score - ordered[1][1]
    if top_score < settings.classification_min_class_score:
        predicted, confidence = "uncertain", round(100 - top_score, 2)
        reasons["uncertain"].append("TOP_CLASS_SCORE_BELOW_THRESHOLD")
    elif margin < settings.classification_min_score_margin:
        predicted, confidence = "uncertain", round(min(95, 50 + (settings.classification_min_score_margin - margin) * 5), 2)
        reasons["uncertain"].append("TOP_CLASS_MARGIN_BELOW_THRESHOLD")
    else:
        predicted, confidence = top_class, round(min(100, top_score + min(margin, 20)), 2)
    scores["uncertain"] = confidence if predicted == "uncertain" else 0.0
    evidence = {"stage_1": "persistent_thermal_source" if persistent else "transient_or_low_recurrence_source" if transient else "intermediate_persistence", "persistence_score": persistence, "baseline_deviation_score": baseline, "baseline_status": feature.baseline_status, "top_score": top_score, "runner_up_score": ordered[1][1], "score_margin": margin, "thresholds": {"persistent": settings.classification_persistent_score, "transient": settings.classification_transient_score, "high_baseline": settings.classification_high_baseline_score, "min_class_score": settings.classification_min_class_score, "min_margin": settings.classification_min_score_margin}}
    existing = db.scalar(select(Classification).where(Classification.detection_id == detection.id))
    if existing:
        existing.predicted_class, existing.confidence, existing.class_scores_json, existing.reason_codes_json = predicted, confidence, scores, reasons
    else:
        existing = Classification(detection_id=detection.id, predicted_class=predicted, confidence=confidence, class_scores_json=scores, reason_codes_json=reasons, model_type="rules_v1", model_version="1.0.0")
        db.add(existing)
    db.commit(); db.refresh(existing)
    return _response(existing, evidence)
