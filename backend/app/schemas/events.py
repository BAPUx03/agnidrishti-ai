from datetime import datetime
from pydantic import BaseModel


class ThermalEventResponse(BaseModel):
    event_id: str
    centroid_latitude: float
    centroid_longitude: float
    first_seen: datetime
    last_seen: datetime
    detection_count: int
    sensors_involved: list[str]
    max_frp: float | None = None
    mean_frp: float | None = None
    latest_classification: str | None = None
    confidence: float | None = None
    persistence_score: float | None = None
    baseline_deviation_score: float | None = None
    risk_score: float | None = None
    risk_priority: str | None = None
    nearest_verified_facility: str | None = None
    land_cover: str | None = None
    state: str | None = None
    review_status: str


class EventContextResponse(BaseModel):
    event: ThermalEventResponse
    latest_detection: dict
    detections: list[dict]
    features: dict
    classification: dict
    risk_evidence: dict
    context_status: str
