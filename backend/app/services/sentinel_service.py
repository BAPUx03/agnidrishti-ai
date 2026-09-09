"""Copernicus Data Space STAC metadata search for Sentinel-2 L2A evidence."""
import math
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.models import SentinelScene, ThermalDetection
from app.schemas.sentinel import SentinelResponse

SOURCE = "Copernicus Data Space"


def _cache_coordinates(lat: float, lon: float) -> tuple[float, float]:
    return round(lat, 3), round(lon, 3)


def _bbox(lat: float, lon: float, radius_m: int) -> list[float]:
    lat_delta = radius_m / 111_320
    lon_delta = radius_m / (111_320 * max(math.cos(math.radians(lat)), 0.01))
    return [lon - lon_delta, lat - lat_delta, lon + lon_delta, lat + lat_delta]


def _response(scene: SentinelScene, lat: float, lon: float) -> SentinelResponse:
    return SentinelResponse(sentinel_status=scene.sentinel_status, latitude=lat, longitude=lon, reference_date=scene.reference_date, radius_m=scene.radius_m, product_id=scene.product_id, acquisition_datetime=scene.acquisition_datetime, cloud_cover=scene.cloud_cover, bbox=scene.bbox, stac_item_url=scene.stac_item_url, assets=scene.assets, source=scene.source)


def _item_url(item: dict[str, Any]) -> str | None:
    for link in item.get("links", []):
        if link.get("rel") in {"self", "canonical"} and link.get("href"):
            return str(link["href"])
    return None


def _assets(item: dict[str, Any]) -> dict[str, str]:
    return {str(key): str(value["href"]) for key, value in item.get("assets", {}).items() if value.get("href")}


async def search_scene(db: Session, lat: float, lon: float, reference_date: date, radius_m: int) -> SentinelResponse:
    cache_lat, cache_lon = _cache_coordinates(lat, lon)
    cached = db.scalar(select(SentinelScene).where(SentinelScene.cache_latitude == cache_lat, SentinelScene.cache_longitude == cache_lon, SentinelScene.reference_date == reference_date, SentinelScene.radius_m == radius_m))
    if cached:
        return _response(cached, lat, lon)
    start = reference_date - timedelta(days=7)
    end = reference_date + timedelta(days=7)
    payload = {"collections": ["sentinel-2-l2a"], "bbox": _bbox(lat, lon, radius_m), "datetime": f"{start.isoformat()}T00:00:00Z/{end.isoformat()}T23:59:59Z", "query": {"eo:cloud_cover": {"lte": 30}}, "sortby": [{"field": "eo:cloud_cover", "direction": "asc"}], "limit": 30}
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=45, headers={"User-Agent": "AgniDrishti-AI/0.1"}) as client:
            response = await client.post(settings.sentinel_stac_url.rstrip("/") + "/search", json=payload)
        response.raise_for_status()
        features = response.json().get("features", [])
    except (httpx.HTTPError, ValueError):
        return SentinelResponse(sentinel_status="unavailable", latitude=lat, longitude=lon, reference_date=reference_date, radius_m=radius_m)
    candidates = [item for item in features if isinstance(item.get("properties", {}).get("eo:cloud_cover"), (int, float)) and item["properties"]["eo:cloud_cover"] <= 30]
    def score(item: dict[str, Any]) -> tuple[float, int]:
        value = item.get("properties", {}).get("datetime", "")
        try:
            temporal_distance = abs((datetime.fromisoformat(value.replace("Z", "+00:00")).date() - reference_date).days)
        except (TypeError, ValueError):
            temporal_distance = 99
        return float(item["properties"]["eo:cloud_cover"]), temporal_distance
    candidates.sort(key=score)
    item = candidates[0] if candidates else None
    if item:
        properties = item.get("properties", {})
        acquisition = properties.get("datetime")
        scene = SentinelScene(cache_latitude=cache_lat, cache_longitude=cache_lon, reference_date=reference_date, radius_m=radius_m, sentinel_status="available", product_id=item.get("id"), acquisition_datetime=datetime.fromisoformat(acquisition.replace("Z", "+00:00")) if acquisition else None, cloud_cover=float(properties["eo:cloud_cover"]), bbox=item.get("bbox"), stac_item_url=_item_url(item), assets=_assets(item), source=SOURCE, raw_item=item)
    else:
        scene = SentinelScene(cache_latitude=cache_lat, cache_longitude=cache_lon, reference_date=reference_date, radius_m=radius_m, sentinel_status="no_scene", source=SOURCE)
    db.add(scene)
    try:
        db.commit()
        db.refresh(scene)
    except IntegrityError:
        db.rollback()
        scene = db.scalar(select(SentinelScene).where(SentinelScene.cache_latitude == cache_lat, SentinelScene.cache_longitude == cache_lon, SentinelScene.reference_date == reference_date, SentinelScene.radius_m == radius_m))
    return _response(scene, lat, lon)


async def enrich_detection(db: Session, detection: ThermalDetection) -> SentinelResponse:
    if detection.sentinel_scene:
        detection.sentinel_status = detection.sentinel_scene.sentinel_status
        db.commit()
        return _response(detection.sentinel_scene, detection.latitude, detection.longitude)
    result = await search_scene(db, detection.latitude, detection.longitude, detection.acq_date, get_settings().sentinel_aoi_radius_m)
    cache_lat, cache_lon = _cache_coordinates(detection.latitude, detection.longitude)
    scene = db.scalar(select(SentinelScene).where(SentinelScene.cache_latitude == cache_lat, SentinelScene.cache_longitude == cache_lon, SentinelScene.reference_date == detection.acq_date, SentinelScene.radius_m == get_settings().sentinel_aoi_radius_m))
    if scene:
        detection.sentinel_scene_id = scene.id
    detection.sentinel_status = result.sentinel_status
    db.commit()
    return result
