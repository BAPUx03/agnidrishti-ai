"""Deterministic risk and evidence layer built from persisted classification/features."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import RiskAssessment, ThermalDetection
from app.schemas.risk import RiskResponse
from app.services.classification_service import classify
from app.services.feature_engine import calculate_features


def _priority(score: float) -> str:
    if score >= 70: return "CRITICAL"
    if score >= 50: return "HIGH"
    if score >= 30: return "MEDIUM"
    return "LOW"


def _response(row: RiskAssessment) -> RiskResponse:
    return RiskResponse.model_validate(row, from_attributes=True)


def assess_risk(db: Session, detection: ThermalDetection) -> RiskResponse:
    classification = classify(db, detection)
    features = calculate_features(db, detection)
    values = features.feature_values
    thermal, spatial, weather, baseline = values["thermal"], values["spatial"], values["weather"], values["baseline"]
    frp = thermal["frp"] or 0
    wind = weather["wind_speed"] or 0
    precipitation = weather["precipitation"]
    deviation = features.baseline_deviation_score
    current_deviation = baseline["current_frp_deviation"]
    verified_within_2km = bool(detection.facility_verified and detection.nearest_verified_facility_distance_m is not None and detection.nearest_verified_facility_distance_m <= 2_000)
    abnormal_increase = bool(deviation is not None and deviation >= 60 and current_deviation is not None and current_deviation > 0)
    score, reasons = 0.0, []
    predicted = classification.predicted_class
    if predicted == "industrial_fire":
        score += 30; reasons.append("INDUSTRIAL_FIRE_BASE:+30")
        if frp >= 20: score += 15; reasons.append("FRP_GTE_20:+15")
        if frp >= 50: score += 10; reasons.append("FRP_GTE_50:+10")
        if deviation is not None and deviation >= 60: score += 20; reasons.append("BASELINE_DEVIATION_GTE_60:+20")
        if verified_within_2km: score += 15; reasons.append("VERIFIED_FACILITY_WITHIN_2KM:+15")
        if classification.confidence >= 70: score += 5; reasons.append("CLASSIFICATION_CONFIDENCE_GTE_70:+5")
        if wind >= 25: score += 5; reasons.append("WIND_GTE_25_KMH:+5")
    elif predicted == "persistent_industrial_heat":
        score += 15; reasons.append("PERSISTENT_INDUSTRIAL_HEAT_BASE:+15")
        if features.persistence_score >= 70: score += 10; reasons.append("PERSISTENCE_GTE_70:+10")
        if deviation is not None and deviation >= 60: score += 25; reasons.append("BASELINE_DEVIATION_GTE_60:+25")
        if abnormal_increase: score += 20; reasons.append("ABNORMAL_FRP_INCREASE:+20")
        if verified_within_2km: score += 10; reasons.append("VERIFIED_FACILITY_WITHIN_2KM:+10")
    elif predicted == "forest_wildfire":
        score += 20; reasons.append("FOREST_WILDFIRE_BASE:+20")
        if frp >= 20: score += 15; reasons.append("FRP_GTE_20:+15")
        if wind >= 25: score += 10; reasons.append("STRONG_WIND_GTE_25_KMH:+10")
        if precipitation is not None and precipitation <= 1: score += 5; reasons.append("LOW_PRECIPITATION_LTE_1MM:+5")
    elif predicted in {"mining_static_heat", "agricultural_burning"}:
        score += 10; reasons.append(f"{predicted.upper()}_LOW_BASE:+10")
        if frp >= 20: score += 15; reasons.append("FRP_GTE_20:+15")
        if abnormal_increase: score += 20; reasons.append("ABNORMAL_FRP_INCREASE:+20")
    else:
        reasons.append("UNCERTAIN_CLASS_NO_CLASS_BASE_RISK:+0")
        if frp >= 50: score += 10; reasons.append("HIGH_FRP_UNCERTAIN_EVENT:+10")
    score = min(100, score)
    missing = []
    for source, status in (("weather", detection.weather_status), ("osm", detection.osm_status), ("industrial_registry", detection.industrial_context_status), ("worldcover", detection.worldcover_status), ("sentinel", detection.sentinel_status)):
        if status in {"unavailable", "pending", None}: missing.append(source)
    priority = _priority(score)
    if priority == "CRITICAL": action = "Immediate control-room escalation; verify with current imagery and notify the responsible facility or district authority."
    elif priority == "HIGH": action = "Analyst review within one hour; compare with recent imagery and facility operating context."
    elif priority == "MEDIUM": action = "Queue for same-shift analyst review and monitor recurrence."
    else: action = "Retain for monitoring; re-evaluate when new FIRMS detections or context arrive."
    facility_text = "near a verified facility" if verified_within_2km else "without a verified facility within 2 km"
    evidence = f"{priority.title()} priority because {predicted.replace('_', ' ')} was assessed with FRP {frp:g}, persistence {features.persistence_score:g}, baseline deviation {deviation if deviation is not None else 'unavailable'}, and {facility_text}."
    existing = db.scalar(select(RiskAssessment).where(RiskAssessment.detection_id == detection.id))
    fields = dict(classification_confidence=classification.confidence, persistence_score=features.persistence_score, baseline_deviation_score=deviation, risk_score=score, risk_priority=priority, risk_reasons=reasons, evidence_summary=evidence, recommended_review_action=action, missing_context_sources=missing)
    if existing:
        for key, value in fields.items(): setattr(existing, key, value)
    else:
        existing = RiskAssessment(detection_id=detection.id, **fields); db.add(existing)
    db.commit(); db.refresh(existing)
    return _response(existing)
