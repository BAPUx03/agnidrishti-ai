"""Open-Meteo hourly lookup with database-backed caching."""
from datetime import date, datetime, time, timezone
from typing import Any
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import ThermalDetection, WeatherObservation
from app.schemas.weather import WeatherData

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY_FIELDS = "temperature_2m,relative_humidity_2m,precipitation,cloud_cover,wind_speed_10m,wind_direction_10m,wind_gusts_10m"


def _cache_coordinates(lat: float, lon: float) -> tuple[float, float]:
    return round(lat, 3), round(lon, 3)


def _hour_at(acq_date: date, acq_time: time) -> datetime:
    return datetime.combine(acq_date, acq_time).replace(minute=0, second=0, microsecond=0)


def _as_weather(row: WeatherObservation) -> WeatherData:
    return WeatherData(latitude=row.latitude, longitude=row.longitude, observed_at=row.observed_at, provider=row.provider, temperature_2m=row.temperature_2m, relative_humidity_2m=row.relative_humidity_2m, precipitation=row.precipitation, cloud_cover=row.cloud_cover, wind_speed_10m=row.wind_speed_10m, wind_direction_10m=row.wind_direction_10m, wind_gusts_10m=row.wind_gusts_10m)


async def get_weather(db: Session, lat: float, lon: float, acq_date: date, acq_time: time) -> WeatherData | None:
    """Return closest hourly weather, caching by rounded coordinate and acquisition hour."""
    cached_lat, cached_lon = _cache_coordinates(lat, lon)
    target = _hour_at(acq_date, acq_time)
    cached = db.scalar(select(WeatherObservation).where(WeatherObservation.latitude == cached_lat, WeatherObservation.longitude == cached_lon, WeatherObservation.observed_at == target))
    if cached:
        return _as_weather(cached)
    is_forecast = acq_date >= datetime.now(timezone.utc).date()
    params: dict[str, str | float] = {"latitude": cached_lat, "longitude": cached_lon, "hourly": HOURLY_FIELDS, "timezone": "UTC"}
    url = FORECAST_URL if is_forecast else ARCHIVE_URL
    if not is_forecast:
        params.update({"start_date": acq_date.isoformat(), "end_date": acq_date.isoformat()})
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, params=params)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        hourly = payload.get("hourly", {})
        times = hourly.get("time", [])
        if not times:
            return None
        index = min(range(len(times)), key=lambda i: abs(datetime.fromisoformat(times[i]) - target))
        observed_at = datetime.fromisoformat(times[index])
        values = {field: hourly.get(field, [None] * len(times))[index] for field in HOURLY_FIELDS.split(",")}
        observation = WeatherObservation(latitude=cached_lat, longitude=cached_lon, observed_at=observed_at, provider="open-meteo-forecast" if is_forecast else "open-meteo-archive", raw_response=payload, **values)
        db.add(observation)
        db.commit()
        db.refresh(observation)
        return _as_weather(observation)
    except (httpx.HTTPError, ValueError, KeyError, IndexError):
        db.rollback()
        return None


async def enrich_detection(db: Session, detection: ThermalDetection) -> WeatherData | None:
    if detection.weather_id and detection.weather:
        detection.weather_status = "available"
        db.commit()
        return _as_weather(detection.weather)
    weather = await get_weather(db, detection.latitude, detection.longitude, detection.acq_date, detection.acq_time)
    if weather is None:
        detection.weather_status = "unavailable"
        db.commit()
        return None
    observation = db.scalar(select(WeatherObservation).where(WeatherObservation.latitude == weather.latitude, WeatherObservation.longitude == weather.longitude, WeatherObservation.observed_at == weather.observed_at))
    detection.weather_id = observation.id if observation else None
    detection.weather_status = "available" if observation else "unavailable"
    db.commit()
    return weather
