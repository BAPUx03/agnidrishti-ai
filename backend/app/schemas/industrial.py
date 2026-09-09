from datetime import datetime
from pydantic import BaseModel, Field


class IndustrialFacilityResponse(BaseModel):
    id: int
    name: str
    facility_type: str
    operator: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    state: str | None = None
    district: str | None = None
    source: str
    source_url: str
    verified: bool
    metadata_json: dict
    created_at: datetime
    updated_at: datetime


class IndustrialNearestResponse(BaseModel):
    industrial_status: str
    latitude: float
    longitude: float
    radius_m: int
    nearest_verified_facility_name: str | None = None
    nearest_verified_facility_type: str | None = None
    nearest_verified_facility_distance_m: float | None = None
    facility_source: str | None = None
    facility_verified: bool | None = None
    facility: IndustrialFacilityResponse | None = None
