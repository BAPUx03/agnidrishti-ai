"""Trusted industrial-facility registry with PPAC/CEA provenance and OSM enrichment."""
import csv
import json
import math
import re
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import PROJECT_ROOT
from app.db.models import IndustrialFacility, ThermalDetection
from app.schemas.industrial import IndustrialFacilityResponse, IndustrialNearestResponse
from app.services.osm_service import get_industrial_context

PPAC_URL = "https://ppac.gov.in/infrastructure/location-of-refineries"
PPAC_CAPACITY_URL = "https://ppac.gov.in/infrastructure/installed-refinery-capacity"
CEA_URL = "https://cea.nic.in/pdm/list-of-power-station/?lang=en"
DATA_DIR = PROJECT_ROOT / "data" / "industrial"


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def distance_m(lat_a: float, lon_a: float, lat_b: float, lon_b: float) -> float:
    earth = 6_371_000
    p1, p2 = math.radians(lat_a), math.radians(lat_b)
    dp, dl = math.radians(lat_b - lat_a), math.radians(lon_b - lon_a)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return earth * 2 * math.atan2(math.sqrt(h), math.sqrt(1 - h))


def _facility(row: IndustrialFacility) -> IndustrialFacilityResponse:
    return IndustrialFacilityResponse.model_validate(row, from_attributes=True)


def _valid_coordinates(lat: str | float | None, lon: str | float | None) -> tuple[float, float] | None:
    try:
        latitude, longitude = float(lat), float(lon)
        return (latitude, longitude) if -90 <= latitude <= 90 and -180 <= longitude <= 180 else None
    except (TypeError, ValueError):
        return None


def _find_duplicate(db: Session, name: str, coordinates: tuple[float, float] | None) -> IndustrialFacility | None:
    candidates = db.scalars(select(IndustrialFacility).where(IndustrialFacility.normalized_name == normalize_name(name))).all()
    for candidate in candidates:
        if coordinates is None or candidate.latitude is None or candidate.longitude is None:
            return candidate
        if distance_m(coordinates[0], coordinates[1], candidate.latitude, candidate.longitude) <= 1_000:
            return candidate
    return None


def _upsert(db: Session, payload: dict) -> IndustrialFacility:
    coordinates = _valid_coordinates(payload.get("latitude"), payload.get("longitude"))
    existing = _find_duplicate(db, payload["name"], coordinates)
    if existing:
        if existing.latitude is None and coordinates:
            existing.latitude, existing.longitude = coordinates
            existing.metadata_json = {**existing.metadata_json, "coordinate_source": payload["source"], "coordinate_source_url": payload["source_url"]}
        if payload["verified"] and not existing.verified:
            existing.verified, existing.source, existing.source_url = True, payload["source"], payload["source_url"]
        return existing
    return IndustrialFacility(name=payload["name"], normalized_name=normalize_name(payload["name"]), facility_type=payload["facility_type"], operator=payload.get("operator"), latitude=coordinates[0] if coordinates else None, longitude=coordinates[1] if coordinates else None, state=payload.get("state"), district=payload.get("district"), source=payload["source"], source_url=payload["source_url"], verified=payload["verified"], metadata_json=payload.get("metadata_json", {}))


def import_official_registry(db: Session) -> tuple[int, int]:
    """Load PPAC seeds and only CEA records with supplied, valid coordinates."""
    created = unresolved = 0
    for item in json.loads((DATA_DIR / "ppac_refineries.json").read_text(encoding="utf-8")):
        row = _upsert(db, {**item, "source": "PPAC", "source_url": PPAC_URL, "verified": True, "metadata_json": {"coordinate_status": "unresolved", "provenance": "PPAC refinery location registry", "capacity_reference_url": PPAC_CAPACITY_URL}})
        if row.id is None:
            db.add(row); created += 1
        if row.latitude is None:
            unresolved += 1
    with (DATA_DIR / "cea_power_stations.csv").open(newline="", encoding="utf-8") as source:
        for item in csv.DictReader(source):
            coordinates = _valid_coordinates(item.get("latitude"), item.get("longitude"))
            if not item.get("name"):
                continue
            row = _upsert(db, {**item, "latitude": coordinates[0] if coordinates else None, "longitude": coordinates[1] if coordinates else None, "source": "CEA", "source_url": CEA_URL, "verified": True, "metadata_json": {"coordinate_status": "resolved" if coordinates else "unresolved", "provenance": "CEA power-station list"}})
            if row.id is None:
                db.add(row); created += 1
            if row.latitude is None:
                unresolved += 1
    db.commit()
    return created, unresolved


def _osm_type(category: str) -> str:
    if "power=plant" in category: return "thermal_power_plant"
    if "mine" in category: return "mine"
    if any(word in category for word in ("petroleum", "oil", "gas", "pipeline")): return "oil_gas_facility"
    return "industrial_complex"


async def merge_osm_facilities(db: Session, lat: float, lon: float, radius: int) -> None:
    context = await get_industrial_context(db, lat, lon, radius)
    if context.osm_status != "available":
        return
    for feature in context.features:
        if not feature.name:
            continue
        row = _upsert(db, {"name": feature.name, "facility_type": _osm_type(feature.category), "latitude": feature.latitude, "longitude": feature.longitude, "source": "OpenStreetMap/Overpass", "source_url": feature.source_endpoint, "verified": False, "metadata_json": {"osm_element_id": feature.osm_element_id, "osm_type": feature.osm_type, "tags": feature.tags}})
        if row.id is None:
            db.add(row)
    db.commit()


async def nearest_facility(db: Session, lat: float, lon: float, radius: int) -> IndustrialNearestResponse:
    import_official_registry(db)
    await merge_osm_facilities(db, lat, lon, radius)
    rows = db.scalars(select(IndustrialFacility).where(IndustrialFacility.latitude.is_not(None), IndustrialFacility.longitude.is_not(None))).all()
    nearby = [(distance_m(lat, lon, row.latitude, row.longitude), row) for row in rows]
    nearby = [(distance, row) for distance, row in nearby if distance <= radius]
    if not nearby:
        return IndustrialNearestResponse(industrial_status="no_facility", latitude=lat, longitude=lon, radius_m=radius)
    verified = [(distance, row) for distance, row in nearby if row.verified]
    distance, row = min(verified or nearby, key=lambda pair: pair[0])
    return IndustrialNearestResponse(industrial_status="available", latitude=lat, longitude=lon, radius_m=radius, nearest_verified_facility_name=row.name, nearest_verified_facility_type=row.facility_type, nearest_verified_facility_distance_m=round(distance, 1), facility_source=row.source, facility_verified=row.verified, facility=_facility(row))


async def enrich_detection(db: Session, detection: ThermalDetection) -> IndustrialNearestResponse:
    result = await nearest_facility(db, detection.latitude, detection.longitude, 10_000)
    detection.industrial_context_status = result.industrial_status
    detection.nearest_verified_facility_name = result.nearest_verified_facility_name
    detection.nearest_verified_facility_type = result.nearest_verified_facility_type
    detection.nearest_verified_facility_distance_m = result.nearest_verified_facility_distance_m
    detection.facility_source = result.facility_source
    detection.facility_verified = result.facility_verified
    db.commit()
    return result
