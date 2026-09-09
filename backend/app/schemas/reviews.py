from datetime import datetime
from pydantic import BaseModel, Field

class ReviewRequest(BaseModel):
    review_status: str = Field(pattern="^(confirmed|reclassified|rejected)$")
    reviewed_class: str | None = None
    reviewer: str = Field(min_length=1, max_length=120)
    notes: str | None = Field(None, max_length=4000)

class ReviewResponse(BaseModel):
    event_id: str
    original_class: str | None
    reviewed_class: str | None
    review_status: str
    reviewer: str
    notes: str | None
    reviewed_at: datetime
