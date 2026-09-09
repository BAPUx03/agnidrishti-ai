from datetime import datetime
from pydantic import BaseModel


class WorldCoverResponse(BaseModel):
    worldcover_status: str
    latitude: float
    longitude: float
    land_cover_code: int | None = None
    land_cover_name: str | None = None
    source: str = "ESA WorldCover 2021 v200"
    tile_name: str | None = None
    sampled_at: datetime | None = None
    is_forest: bool | None = None
    is_cropland: bool | None = None
    is_built_up: bool | None = None
    is_water: bool | None = None
    is_natural_vegetation: bool | None = None
