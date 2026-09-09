"""Fetch one real India FIRMS hotspot, persist it, and print its matched Open-Meteo weather."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import select  # noqa: E402
from app.db.models import ThermalDetection  # noqa: E402
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.firms_service import INDIA_BBOX, fetch_firms, persist_detections  # noqa: E402
from app.services.weather_service import enrich_detection  # noqa: E402


async def main() -> None:
    init_database()
    hotspots, raw_file, raw_rows = await fetch_firms("VIIRS_NOAA20_NRT", INDIA_BBOX, 5)
    if not hotspots:
        print("FIRMS returned no recent India hotspots.")
        return
    hotspot, raw = hotspots[0], raw_rows[0]
    with SessionLocal() as db:
        persist_detections(db, [hotspot], [raw])
        sensor = hotspot.instrument or hotspot.satellite or hotspot.source
        detection = db.scalar(select(ThermalDetection).where(ThermalDetection.latitude == hotspot.latitude, ThermalDetection.longitude == hotspot.longitude, ThermalDetection.acq_date == hotspot.acq_date, ThermalDetection.acq_time == hotspot.acq_time, ThermalDetection.sensor == sensor))
        weather = await enrich_detection(db, detection)
        print("HOTSPOT:", hotspot.model_dump_json())
        print("WEATHER STATUS:", detection.weather_status)
        print("MATCHED WEATHER:", weather.model_dump_json() if weather else "unavailable")
        print("RAW FIRMS FILE:", raw_file)


if __name__ == "__main__":
    asyncio.run(main())
