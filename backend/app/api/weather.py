from datetime import date, time
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api.firms import get_db
from app.db.models import ThermalDetection
from app.schemas.weather import WeatherResponse
from app.services.weather_service import enrich_detection, get_weather

router = APIRouter(tags=["weather"])


@router.get("/api/weather", response_model=WeatherResponse)
async def weather_at_location(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180), target_date: date | None = None, target_time: time | None = None, db: Session = Depends(get_db)) -> WeatherResponse:
    weather = await get_weather(db, lat, lon, target_date or date.today(), target_time or datetime_now_utc_time())
    return WeatherResponse(weather_status="available" if weather else "unavailable", weather=weather)


def datetime_now_utc_time() -> time:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).time()


@router.get("/api/firms/hotspots/{detection_id}/weather", response_model=WeatherResponse)
async def hotspot_weather(detection_id: int, db: Session = Depends(get_db)) -> WeatherResponse:
    detection = db.get(ThermalDetection, detection_id)
    if not detection:
        raise HTTPException(status_code=404, detail="Thermal detection not found")
    weather = await enrich_detection(db, detection)
    return WeatherResponse(weather_status=detection.weather_status, weather=weather)
