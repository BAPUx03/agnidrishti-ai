"""Find real current FIRMS detections in requested WorldCover classes and print raster results."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.firms_service import INDIA_BBOX, fetch_firms  # noqa: E402
from app.services.worldcover_service import sample_worldcover  # noqa: E402

TARGETS = {"forest": 10, "cropland": 40, "built-up/industrial": 50}


async def main() -> None:
    hotspots, _, _ = await fetch_firms("VIIRS_NOAA20_NRT", INDIA_BBOX, 5)
    found: set[int] = set()
    for hotspot in hotspots:
        result = await sample_worldcover(hotspot.latitude, hotspot.longitude)
        if result.land_cover_code not in TARGETS.values() or result.land_cover_code in found:
            continue
        found.add(result.land_cover_code)
        label = next(name for name, code in TARGETS.items() if code == result.land_cover_code)
        print(f"{label.upper()} HOTSPOT:", hotspot.model_dump_json())
        print("LAND COVER:", result.model_dump_json())
        if found == set(TARGETS.values()):
            break
    for label, code in TARGETS.items():
        if code not in found:
            print(f"No current FIRMS hotspot with WorldCover {label} (code {code}) was found in this API response.")


if __name__ == "__main__":
    asyncio.run(main())
