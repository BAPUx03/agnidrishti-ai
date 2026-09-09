"""NASA FIRMS Area API client and normalizer."""
import csv
import io
import json
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import ThermalDetection
from app.schemas.firms import FirmsHotspot

INDIA_BBOX = "68,6,97.5,37.5"
SOURCES = {"VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT", "MODIS_NRT"}
STATE_BBOXES = {"gujarat": "68,20,74.6,24.8", "maharashtra": "72.6,15.6,80.9,22.1", "madhya_pradesh": "74.0,21.0,82.8,26.9", "rajasthan": "69.5,23.0,78.5,30.5", "odisha": "81.3,17.7,87.6,22.6"}


def _number(value: str | None) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except ValueError:
        return None


def _acq_time(value: str | None) -> time:
    return datetime.strptime(str(value or "0").zfill(4), "%H%M").time()


def normalize_detection(row: dict[str, str], source: str) -> FirmsHotspot:
    try:
        acq_date = date.fromisoformat(row["acq_date"])
        return FirmsHotspot(latitude=float(row["latitude"]), longitude=float(row["longitude"]), acq_date=acq_date, acq_time=_acq_time(row.get("acq_time")), satellite=row.get("satellite"), instrument=row.get("instrument"), confidence=str(row["confidence"]) if row.get("confidence") not in (None, "") else None, frp=_number(row.get("frp")), brightness=_number(row.get("bright_ti4") or row.get("brightness")), daynight=row.get("daynight"), scan=_number(row.get("scan")), track=_number(row.get("track")), source=source)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Malformed FIRMS row: {exc}") from exc


async def fetch_firms(source: str, bbox: str, days: int) -> tuple[list[FirmsHotspot], str, list[dict[str, str]]]:
    settings = get_settings()
    if not settings.firms_map_key.strip():
        raise HTTPException(status_code=503, detail="FIRMS is not configured. Set FIRMS_MAP_KEY in .env and restart the backend.")
    if source not in SOURCES:
        raise HTTPException(status_code=422, detail=f"Unsupported source. Choose one of: {', '.join(sorted(SOURCES))}")
    url = f"{settings.firms_api_base_url}/{quote(settings.firms_map_key.strip())}/{source}/{bbox}/{days}"
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.get(url)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"NASA FIRMS Area API request failed: {exc}") from exc
    raw_text = response.text
    reader = csv.DictReader(io.StringIO(raw_text))
    rows = list(reader)
    # A header-only CSV is a valid FIRMS response when no detections exist in
    # the requested area/time window. Treat malformed or non-CSV provider
    # responses as errors, but allow an empty detection result through.
    required_columns = {"latitude", "longitude", "acq_date", "acq_time"}
    if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
        raise HTTPException(status_code=502, detail="NASA FIRMS returned an unreadable CSV response")
    raw_dir = Path(settings.firms_raw_response_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_file = raw_dir / f"firms_{source}_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.csv"
    raw_file.write_text(raw_text, encoding="utf-8")
    try:
        records = [normalize_detection(row, source) for row in rows]
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return records, str(raw_file), rows


def persist_detections(db: Session, records: list[FirmsHotspot], raw_rows: list[dict[str, str]]) -> tuple[int, int]:
    stored = duplicates = 0
    for record, raw in zip(records, raw_rows, strict=True):
        sensor = record.instrument or record.satellite or record.source
        existing = db.scalar(select(ThermalDetection.id).where(ThermalDetection.latitude == record.latitude, ThermalDetection.longitude == record.longitude, ThermalDetection.acq_date == record.acq_date, ThermalDetection.acq_time == record.acq_time, ThermalDetection.sensor == sensor))
        if existing:
            duplicates += 1
            continue
        db.add(ThermalDetection(sensor=sensor, raw_detection=json.loads(json.dumps(raw)), **record.model_dump()))
        try:
            db.commit()
            stored += 1
        except IntegrityError:
            db.rollback()
            duplicates += 1
    return stored, duplicates
