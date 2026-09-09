from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import EventReview, ThermalEvent
from app.schemas.reviews import ReviewRequest, ReviewResponse

router = APIRouter(tags=["Reviews"])

def as_response(row: EventReview) -> ReviewResponse:
    event = row.__dict__.get("event")
    return ReviewResponse(event_id=event.event_id if event else str(row.event_id), original_class=row.original_class, reviewed_class=row.reviewed_class, review_status=row.review_status, reviewer=row.reviewer, notes=row.notes, reviewed_at=row.reviewed_at)

@router.post("/api/events/{event_id}/review", response_model=ReviewResponse)
def review_event(event_id: str, body: ReviewRequest, db: Session = Depends(get_db)) -> ReviewResponse:
    event = db.scalar(select(ThermalEvent).where(ThermalEvent.event_id == event_id))
    if not event: raise HTTPException(status_code=404, detail="Thermal event not found")
    row = EventReview(event_id=event.id, original_class=event.latest_classification, reviewed_class=body.reviewed_class, review_status=body.review_status, reviewer=body.reviewer, notes=body.notes)
    event.review_status = body.review_status
    if body.reviewed_class: event.latest_classification = body.reviewed_class
    db.add(row); db.commit(); db.refresh(row)
    return ReviewResponse(event_id=event.event_id, original_class=row.original_class, reviewed_class=row.reviewed_class, review_status=row.review_status, reviewer=row.reviewer, notes=row.notes, reviewed_at=row.reviewed_at)

@router.get("/api/reviews", response_model=list[ReviewResponse])
def reviews(db: Session = Depends(get_db)) -> list[ReviewResponse]:
    rows = db.execute(select(EventReview, ThermalEvent).join(ThermalEvent, ThermalEvent.id == EventReview.event_id).order_by(EventReview.reviewed_at.desc())).all()
    return [ReviewResponse(event_id=event.event_id, original_class=row.original_class, reviewed_class=row.reviewed_class, review_status=row.review_status, reviewer=row.reviewer, notes=row.notes, reviewed_at=row.reviewed_at) for row, event in rows]
