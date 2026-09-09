from datetime import datetime
from pydantic import BaseModel


class ClassificationResponse(BaseModel):
    detection_id: int
    predicted_class: str
    confidence: float
    class_scores: dict[str, float]
    reason_codes: dict[str, list[str]]
    evidence_summary: dict
    model_type: str
    model_version: str
    created_at: datetime
