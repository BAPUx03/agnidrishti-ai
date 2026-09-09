from datetime import datetime
from pydantic import BaseModel


class EventFeaturesResponse(BaseModel):
    detection_id: int
    persistence_score: float
    baseline_deviation_score: float | None = None
    baseline_status: str
    feature_values: dict
    feature_reasons: dict
    calculated_at: datetime
