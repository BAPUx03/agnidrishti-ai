from datetime import date, time
from pydantic import BaseModel, Field


class FirmsHotspot(BaseModel):
    latitude: float
    longitude: float
    acq_date: date
    acq_time: time
    satellite: str | None = None
    instrument: str | None = None
    confidence: str | None = None
    frp: float | None = None
    brightness: float | None = None
    daynight: str | None = None
    scan: float | None = None
    track: float | None = None
    source: str
    weather_status: str = "pending"
    osm_status: str = "pending"
    nearest_industrial_name: str | None = None
    nearest_industrial_type: str | None = None
    nearest_industrial_distance_m: float | None = None
    worldcover_status: str = "pending"
    land_cover_code: int | None = None
    land_cover_name: str | None = None
    is_forest: bool | None = None
    is_cropland: bool | None = None
    is_built_up: bool | None = None
    is_water: bool | None = None
    is_natural_vegetation: bool | None = None
    sentinel_status: str = "pending"
    sentinel_product_id: str | None = None
    sentinel_acquisition_datetime: str | None = None
    sentinel_cloud_cover: float | None = None
    industrial_context_status: str = "pending"
    nearest_verified_facility_name: str | None = None
    nearest_verified_facility_type: str | None = None
    nearest_verified_facility_distance_m: float | None = None
    facility_source: str | None = None
    facility_verified: bool | None = None
    persistence_score: float | None = None
    baseline_deviation_score: float | None = None
    baseline_status: str | None = None


class FirmsResponse(BaseModel):
    source: str
    bbox: str
    fetched: int = Field(description="Records returned by FIRMS after optional filters")
    stored: int = Field(description="New records stored in the database")
    duplicates: int
    raw_response_file: str
    hotspots: list[FirmsHotspot]
