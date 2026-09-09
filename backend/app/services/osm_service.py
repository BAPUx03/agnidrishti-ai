"""Bounded Overpass industrial-context enrichment with persisted cache and fallback."""
import asyncio
import math
from typing import Any
import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.models import OsmContextFeature, OsmContextQuery, ThermalDetection
from app.schemas.osm import OsmContextResponse, OsmFeature

USER_AGENT = "AgniDrishti-AI/0.1 (SIH26162 industrial-fire-context)"
FILTERS = ['["landuse"="industrial"]', '["industrial"]', '["man_made"="works"]', '["power"="plant"]', '["power"="generator"]', '["craft"]', '["mine"]', '["man_made"="petroleum_well"]', '["man_made"="storage_tank"]', '["amenity"="fuel"]', '["pipeline"]', '["substance"="gas"]', '["substance"="oil"]']


def _cache_coordinates(lat: float, lon: float) -> tuple[float, float]:
    return round(lat, 3), round(lon, 3)


def _distance_m(lat_a: float, lon_a: float, lat_b: float, lon_b: float) -> float:
    radius = 6_371_000
    a1, a2 = math.radians(lat_a), math.radians(lat_b)
    da, db = math.radians(lat_b - lat_a), math.radians(lon_b - lon_a)
    h = math.sin(da / 2) ** 2 + math.cos(a1) * math.cos(a2) * math.sin(db / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(h), math.sqrt(1 - h))


def _category(tags: dict[str, str]) -> str:
    for key in ("industrial", "power", "craft", "mine", "man_made", "landuse", "amenity", "pipeline", "substance"):
        if tags.get(key):
            return f"{key}={tags[key]}"
    return "industrial-context"


def _query(lat: float, lon: float, radius: int) -> str:
    clauses = "".join(f"nwr(around:{radius},{lat},{lon}){filter};" for filter in FILTERS)
    return f"[out:json][timeout:25];({clauses});out center tags;"


def _from_cache(db: Session, lat: float, lon: float, radius: int) -> list[OsmFeature] | None:
    cache_lat, cache_lon = _cache_coordinates(lat, lon)
    query = db.scalar(select(OsmContextQuery).where(OsmContextQuery.cache_latitude == cache_lat, OsmContextQuery.cache_longitude == cache_lon, OsmContextQuery.radius_m == radius))
    if not query:
        return None
    rows = db.scalars(select(OsmContextFeature).where(OsmContextFeature.cache_latitude == cache_lat, OsmContextFeature.cache_longitude == cache_lon, OsmContextFeature.radius_m == radius).order_by(OsmContextFeature.distance_m)).all()
    return [OsmFeature(osm_element_id=r.osm_element_id, osm_type=r.osm_type, name=r.name, category=r.category, latitude=r.latitude, longitude=r.longitude, tags=r.tags, distance_m=r.distance_m, source_endpoint=r.source_endpoint) for r in rows]


async def _request(query: str) -> tuple[dict[str, Any] | None, str | None]:
    settings = get_settings()
    for endpoint in (settings.osm_overpass_url, settings.osm_overpass_fallback_url):
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=35, headers={"User-Agent": USER_AGENT}) as client:
                    response = await client.post(endpoint, data={"data": query})
                if response.status_code == 429:
                    await asyncio.sleep(2 ** attempt)
                    continue
                response.raise_for_status()
                return response.json(), endpoint
            except (httpx.HTTPError, ValueError):
                break
    return None, None


async def get_industrial_context(db: Session, lat: float, lon: float, radius: int) -> OsmContextResponse:
    cached = _from_cache(db, lat, lon, radius)
    if cached is not None:
        return _response("available", lat, lon, radius, cached)
    payload, endpoint = await _request(_query(lat, lon, radius))
    if payload is None or endpoint is None:
        return _response("unavailable", lat, lon, radius, [])
    cache_lat, cache_lon = _cache_coordinates(lat, lon)
    features: list[OsmFeature] = []
    seen: set[tuple[str, int]] = set()
    for element in payload.get("elements", []):
        element_id = element.get("id")
        element_type = element.get("type")
        if not isinstance(element_id, int) or element_type not in {"node", "way", "relation"} or (element_type, element_id) in seen:
            continue
        point_lat = element.get("lat", element.get("center", {}).get("lat"))
        point_lon = element.get("lon", element.get("center", {}).get("lon"))
        if point_lat is None or point_lon is None:
            continue
        seen.add((element_type, element_id))
        tags = {str(k): str(v) for k, v in element.get("tags", {}).items()}
        feature = OsmFeature(osm_element_id=element_id, osm_type=element_type, name=tags.get("name"), category=_category(tags), latitude=float(point_lat), longitude=float(point_lon), tags=tags, distance_m=round(_distance_m(lat, lon, float(point_lat), float(point_lon)), 1), source_endpoint=endpoint)
        features.append(feature)
        db.add(OsmContextFeature(cache_latitude=cache_lat, cache_longitude=cache_lon, radius_m=radius, **feature.model_dump()))
    db.add(OsmContextQuery(cache_latitude=cache_lat, cache_longitude=cache_lon, radius_m=radius, source_endpoint=endpoint))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        features = _from_cache(db, lat, lon, radius) or []
    return _response("available", lat, lon, radius, sorted(features, key=lambda item: item.distance_m))


def _response(status: str, lat: float, lon: float, radius: int, features: list[OsmFeature]) -> OsmContextResponse:
    nearest = min(features, key=lambda item: item.distance_m) if features else None
    return OsmContextResponse(osm_status=status, latitude=lat, longitude=lon, radius_m=radius, nearest_industrial_name=nearest.name if nearest else None, nearest_industrial_type=nearest.category if nearest else None, nearest_industrial_distance_m=nearest.distance_m if nearest else None, features=features)


async def enrich_detection(db: Session, detection: ThermalDetection) -> OsmContextResponse:
    context = await get_industrial_context(db, detection.latitude, detection.longitude, get_settings().osm_context_radius_m)
    detection.osm_status = context.osm_status
    detection.nearest_industrial_name = context.nearest_industrial_name
    detection.nearest_industrial_type = context.nearest_industrial_type
    detection.nearest_industrial_distance_m = context.nearest_industrial_distance_m
    db.commit()
    return context
