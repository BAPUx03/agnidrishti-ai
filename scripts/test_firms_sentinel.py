"""Fetch one real FIRMS hotspot and print its selected Sentinel-2 L2A evidence."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.firms_service import INDIA_BBOX, fetch_firms  # noqa: E402
from app.services.sentinel_service import search_scene  # noqa: E402


async def main() -> None:
    init_database()
    hotspots, _, _ = await fetch_firms("VIIRS_NOAA20_NRT", INDIA_BBOX, 5)
    if not hotspots:
        print("FIRMS returned no recent India hotspots.")
        return
    hotspot = hotspots[0]
    with SessionLocal() as db:
        scene = await search_scene(db, hotspot.latitude, hotspot.longitude, hotspot.acq_date, 3000)
    print("HOTSPOT:", hotspot.model_dump_json())
    print("SENTINEL STATUS:", scene.sentinel_status)
    print("SELECTED SCENE ID:", scene.product_id)
    print("ACQUISITION DATETIME:", scene.acquisition_datetime)
    print("CLOUD COVER:", scene.cloud_cover)
    print("STAC ITEM URL:", scene.stac_item_url)


if __name__ == "__main__":
    asyncio.run(main())
