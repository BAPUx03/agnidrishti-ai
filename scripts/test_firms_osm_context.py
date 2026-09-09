"""Fetch one real FIRMS hotspot and print nearby real OSM industrial context."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.firms_service import INDIA_BBOX, fetch_firms  # noqa: E402
from app.services.osm_service import get_industrial_context  # noqa: E402


async def main() -> None:
    init_database()
    hotspots, _, _ = await fetch_firms("VIIRS_NOAA20_NRT", INDIA_BBOX, 5)
    if not hotspots:
        print("FIRMS returned no recent India hotspots.")
        return
    hotspot = hotspots[0]
    with SessionLocal() as db:
        context = await get_industrial_context(db, hotspot.latitude, hotspot.longitude, 5000)
    print("HOTSPOT:", hotspot.model_dump_json())
    print("OSM STATUS:", context.osm_status)
    print("NEAREST INDUSTRIAL NAME:", context.nearest_industrial_name)
    print("NEAREST INDUSTRIAL TYPE:", context.nearest_industrial_type)
    print("NEAREST INDUSTRIAL DISTANCE M:", context.nearest_industrial_distance_m)
    for feature in context.features[:10]:
        print(feature.model_dump_json())


if __name__ == "__main__":
    asyncio.run(main())
