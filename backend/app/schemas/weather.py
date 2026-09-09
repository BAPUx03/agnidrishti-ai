from datetime import datetime
from pydantic import BaseModel


class WeatherData(BaseModel):
    latitude: float
    longitude: float
    observed_at: datetime
    provider: str
    temperature_2m: float | None = None
    relative_humidity_2m: float | None = None
    precipitation: float | None = None
    cloud_cover: float | None = None
    wind_speed_10m: float | None = None
    wind_direction_10m: float | None = None
    wind_gusts_10m: float | None = None


class WeatherResponse(BaseModel):
    weather_status: str
    weather: WeatherData | None = None
