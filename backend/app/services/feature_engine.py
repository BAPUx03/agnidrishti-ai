"""Deterministic, explainable feature engineering from persisted detection evidence."""
import math
import statistics
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.core.config import get_settings
from app.db.models import EventFeatures, ThermalDetection
from app.schemas.features import EventFeaturesResponse


def _distance_m(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    earth = 6_371_000
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = math.radians(b_lat - a_lat), math.radians(b_lon - a_lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return earth * 2 * math.atan2(math.sqrt(h), math.sqrt(1 - h))


def _event_time(row: ThermalDetection) -> datetime:
    return datetime.combine(row.acq_date, row.acq_time)


def _confidence(value: str | None) -> float | None:
    if value is None: return None
    try: return float(value)
    except ValueError: return {"l": 20.0, "n": 50.0, "h": 90.0, "low": 20.0, "nominal": 50.0, "high": 90.0}.get(value.lower())


def _response(row: EventFeatures) -> EventFeaturesResponse:
    return EventFeaturesResponse(detection_id=row.detection_id, persistence_score=row.persistence_score, baseline_deviation_score=row.baseline_deviation_score, baseline_status=row.baseline_status, feature_values=row.feature_values, feature_reasons=row.feature_reasons, calculated_at=row.calculated_at)


def _persistence(history: list[ThermalDetection], current: ThermalDetection, radius: int) -> tuple[float, dict]:
    all_events = history + [current]
    unique_days = len({row.acq_date for row in all_events})
    frps = [row.frp for row in all_events if row.frp is not None and row.frp > 0]
    distances = [_distance_m(current.latitude, current.longitude, row.latitude, row.longitude) for row in history]
    recurrence_component = min(len(history) / 10, 1) * 30
    unique_days_component = min(unique_days / 10, 1) * 25
    spatial_component = (max(0, 1 - statistics.mean(distances) / radius) * 20) if distances else 0
    daynight = [row.daynight for row in all_events if row.daynight in {"D", "N"}]
    behavior_component = (max(daynight.count("D"), daynight.count("N")) / len(daynight) * 10) if len(daynight) >= 2 else 0
    if len(frps) >= 2 and statistics.mean(frps) > 0:
        stability = max(0, 1 - statistics.pstdev(frps) / statistics.mean(frps))
        frp_component = stability * 15
    else:
        stability, frp_component = None, 0
    score = round(min(100, recurrence_component + unique_days_component + spatial_component + behavior_component + frp_component), 2)
    return score, {"formula": "min(history_count/10,1)*30 + min(unique_detection_days/10,1)*25 + max(0,1-mean_distance_m/radius_m)*20 + dominant_daynight_ratio*10 (only >=2 observations) + max(0,1-FRP_std/FRP_mean)*15 (only >=2 FRP values)", "history_count": len(history), "unique_detection_days": unique_days, "mean_distance_m": round(statistics.mean(distances), 2) if distances else None, "daynight_observations": len(daynight), "frp_stability": round(stability, 4) if stability is not None else None, "components": {"recurrence_frequency": round(recurrence_component, 2), "unique_days": round(unique_days_component, 2), "spatial_consistency": round(spatial_component, 2), "daynight_behavior": round(behavior_component, 2), "frp_stability": round(frp_component, 2)}}


def calculate_features(db: Session, detection: ThermalDetection, radius_m: int | None = None) -> EventFeaturesResponse:
    radius = radius_m or get_settings().feature_recurrence_radius_m
    current_time = _event_time(detection)
    min_lat = detection.latitude - radius / 111_320
    lon_delta = radius / (111_320 * max(math.cos(math.radians(detection.latitude)), .01))
    rows = db.scalars(select(ThermalDetection).options(selectinload(ThermalDetection.weather)).where(ThermalDetection.id != detection.id, ThermalDetection.latitude.between(min_lat, detection.latitude + radius / 111_320), ThermalDetection.longitude.between(detection.longitude - lon_delta, detection.longitude + lon_delta), ThermalDetection.acq_date >= detection.acq_date - timedelta(days=90), ThermalDetection.acq_date <= detection.acq_date)).all()
    history = [row for row in rows if _distance_m(detection.latitude, detection.longitude, row.latitude, row.longitude) <= radius and _event_time(row) <= current_time]
    persistence_score, persistence_reason = _persistence(history, detection, radius)
    frp_history = [row.frp for row in history if row.frp is not None]
    if len(frp_history) >= 5 and detection.frp is not None:
        mean, median, std = statistics.mean(frp_history), statistics.median(frp_history), statistics.pstdev(frp_history)
        deviation = detection.frp - mean
        deviation_score = round(min(100, abs(deviation) / (3 * std) * 100), 2) if std > 0 else (0.0 if deviation == 0 else 100.0)
        baseline_status = "available"
    else:
        mean = median = std = deviation = deviation_score = None
        baseline_status = "insufficient_history"
    weather = detection.weather
    all_events = history + [detection]
    values = {"thermal": {"frp": detection.frp, "brightness": detection.brightness, "confidence": _confidence(detection.confidence), "confidence_raw": detection.confidence, "daynight": detection.daynight, "scan": detection.scan, "track": detection.track}, "spatial": {"nearest_industrial_distance_m": detection.nearest_industrial_distance_m, "nearest_industrial_type": detection.nearest_industrial_type, "verified_facility_nearby": bool(detection.facility_verified and detection.nearest_verified_facility_distance_m is not None and detection.nearest_verified_facility_distance_m <= radius), "land_cover_code": detection.land_cover_code, "is_forest": detection.is_forest, "is_cropland": detection.is_cropland, "is_built_up": detection.is_built_up, "mining_context": bool(detection.nearest_industrial_type and "mine" in detection.nearest_industrial_type.lower())}, "weather": {"temperature": weather.temperature_2m if weather else None, "humidity": weather.relative_humidity_2m if weather else None, "precipitation": weather.precipitation if weather else None, "cloud_cover": weather.cloud_cover if weather else None, "wind_speed": weather.wind_speed_10m if weather else None, "wind_direction": weather.wind_direction_10m if weather else None, "wind_gusts": weather.wind_gusts_10m if weather else None}, "temporal": {"detections_same_area_24h": sum(1 for row in history if current_time - timedelta(hours=24) <= _event_time(row) <= current_time), "recurrence_7d": sum(1 for row in history if _event_time(row) >= current_time - timedelta(days=7)), "recurrence_30d": sum(1 for row in history if _event_time(row) >= current_time - timedelta(days=30)), "recurrence_90d": len(history), "days_since_previous_detection": round((current_time - max((_event_time(row) for row in history), default=current_time)).total_seconds() / 86400, 3) if history else None, "night_detection_ratio": round(sum(1 for row in all_events if row.daynight == "N") / len([row for row in all_events if row.daynight in {"D", "N"}]), 4) if any(row.daynight in {"D", "N"} for row in all_events) else None}, "baseline": {"historical_mean_frp": mean, "historical_median_frp": median, "historical_std_frp": std, "current_frp_deviation": deviation, "sample_count": len(frp_history)}}
    reasons = {"persistence": persistence_reason, "baseline": {"formula": "min(100, abs(current_frp-historical_mean_frp)/(3*historical_std_frp)*100); std=0 yields 0 for equal FRP, 100 otherwise", "status": baseline_status, "minimum_history_records": 5, "history_records_used": len(frp_history), "data_scope": f"stored FIRMS detections within {radius} m and 90 days only"}, "data_availability": {"weather_status": detection.weather_status, "worldcover_status": detection.worldcover_status, "osm_status": detection.osm_status, "industrial_context_status": detection.industrial_context_status}}
    existing = db.scalar(select(EventFeatures).where(EventFeatures.detection_id == detection.id))
    if existing:
        existing.persistence_score, existing.baseline_deviation_score, existing.baseline_status, existing.feature_values, existing.feature_reasons = persistence_score, deviation_score, baseline_status, values, reasons
    else:
        existing = EventFeatures(detection_id=detection.id, persistence_score=persistence_score, baseline_deviation_score=deviation_score, baseline_status=baseline_status, feature_values=values, feature_reasons=reasons)
        db.add(existing)
    db.commit(); db.refresh(existing)
    return _response(existing)
