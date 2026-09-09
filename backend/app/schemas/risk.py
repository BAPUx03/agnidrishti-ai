from datetime import datetime
from pydantic import BaseModel


class RiskResponse(BaseModel):
    detection_id: int
    classification_confidence: float
    persistence_score: float
    baseline_deviation_score: float | None = None
    risk_score: float
    risk_priority: str
    risk_reasons: list[str]
    evidence_summary: str
    recommended_review_action: str
    missing_context_sources: list[str]
    created_at: datetime
