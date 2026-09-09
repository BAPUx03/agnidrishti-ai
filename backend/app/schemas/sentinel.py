from datetime import date, datetime
from pydantic import BaseModel


class SentinelResponse(BaseModel):
    sentinel_status: str
    latitude: float
    longitude: float
    reference_date: date
    radius_m: int
    product_id: str | None = None
    acquisition_datetime: datetime | None = None
    cloud_cover: float | None = None
    bbox: list[float] | None = None
    stac_item_url: str | None = None
    assets: dict[str, str] | None = None
    source: str = "Copernicus Data Space"
