"""ESA WorldCover v200 raster sampling; never uses WMS/RGB imagery."""
import math
from datetime import datetime, timezone
from pathlib import Path
import httpx
import rasterio
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.models import ThermalDetection
from app.schemas.worldcover import WorldCoverResponse

SOURCE = "ESA WorldCover 2021 v200"
CLASSES = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up", 60: "Bare / sparse vegetation", 70: "Snow and ice", 80: "Permanent water bodies", 90: "Herbaceous wetland", 95: "Mangroves", 100: "Moss and lichen"}


def tile_name(lat: float, lon: float) -> str:
    """Return the lower-left 3×3 degree WorldCover tile designation."""
    tile_lat, tile_lon = math.floor(lat / 3) * 3, math.floor(lon / 3) * 3
    lat_prefix, lon_prefix = ("N" if tile_lat >= 0 else "S"), ("E" if tile_lon >= 0 else "W")
    return f"{lat_prefix}{abs(tile_lat):02d}{lon_prefix}{abs(tile_lon):03d}"


def _file_for(tile: str) -> Path:
    return Path(get_settings().worldcover_cache_dir) / f"ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"


async def _ensure_tile(tile: str) -> Path | None:
    target = _file_for(tile)
    if target.exists() and target.stat().st_size > 0:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".part")
    url = f"{get_settings().worldcover_base_url}/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
    try:
        async with httpx.AsyncClient(timeout=120, follow_redirects=True) as client:
            async with client.stream("GET", url, headers={"User-Agent": "AgniDrishti-AI/0.1"}) as response:
                response.raise_for_status()
                with temporary.open("wb") as output:
                    async for chunk in response.aiter_bytes():
                        output.write(chunk)
        temporary.replace(target)
        return target
    except (httpx.HTTPError, OSError):
        temporary.unlink(missing_ok=True)
        return None


def _result(lat: float, lon: float, tile: str | None, code: int | None) -> WorldCoverResponse:
    if code not in CLASSES:
        return WorldCoverResponse(worldcover_status="unavailable", latitude=lat, longitude=lon, tile_name=tile)
    return WorldCoverResponse(worldcover_status="available", latitude=lat, longitude=lon, land_cover_code=code, land_cover_name=CLASSES[code], tile_name=tile, sampled_at=datetime.now(timezone.utc), is_forest=code in {10, 95}, is_cropland=code == 40, is_built_up=code == 50, is_water=code == 80, is_natural_vegetation=code in {10, 20, 30, 90, 95, 100})


async def sample_worldcover(lat: float, lon: float) -> WorldCoverResponse:
    tile = tile_name(lat, lon)
    path = await _ensure_tile(tile)
    if path is None:
        return _result(lat, lon, tile, None)
    try:
        # WorldCover Map COG is EPSG:4326; sample is raster data, never display imagery.
        with rasterio.open(path) as dataset:
            sample = next(dataset.sample([(lon, lat)], masked=True))
            mask = getattr(sample, "mask", False)
            if mask.any() if hasattr(mask, "any") else bool(mask):
                return _result(lat, lon, tile, None)
            code = int(sample[0])
        return _result(lat, lon, tile, code)
    except (rasterio.errors.RasterioError, OSError, StopIteration, ValueError, TypeError):
        return _result(lat, lon, tile, None)


async def enrich_detection(db: Session, detection: ThermalDetection) -> WorldCoverResponse:
    if detection.worldcover_status == "available":
        return WorldCoverResponse(worldcover_status="available", latitude=detection.latitude, longitude=detection.longitude, land_cover_code=detection.land_cover_code, land_cover_name=detection.land_cover_name, tile_name=detection.worldcover_tile_name, sampled_at=detection.land_cover_sampled_at, is_forest=detection.is_forest, is_cropland=detection.is_cropland, is_built_up=detection.is_built_up, is_water=detection.is_water, is_natural_vegetation=detection.is_natural_vegetation)
    result = await sample_worldcover(detection.latitude, detection.longitude)
    detection.worldcover_status = result.worldcover_status
    detection.land_cover_code = result.land_cover_code
    detection.land_cover_name = result.land_cover_name
    detection.land_cover_source = SOURCE if result.worldcover_status == "available" else None
    detection.worldcover_tile_name = result.tile_name
    detection.land_cover_sampled_at = result.sampled_at
    detection.is_forest, detection.is_cropland, detection.is_built_up = result.is_forest, result.is_cropland, result.is_built_up
    detection.is_water, detection.is_natural_vegetation = result.is_water, result.is_natural_vegetation
    db.commit()
    return result
