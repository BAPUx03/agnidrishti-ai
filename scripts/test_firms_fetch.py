"""Fetch and print ten recent India hotspots using the real FIRMS Area API."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.firms_service import INDIA_BBOX, fetch_firms  # noqa: E402


async def main() -> None:
    hotspots, raw_file, _ = await fetch_firms("VIIRS_NOAA20_NRT", INDIA_BBOX, 5)
    print(f"Saved raw FIRMS response: {raw_file}")
    for hotspot in hotspots[:10]:
        print(hotspot.model_dump_json())


if __name__ == "__main__":
    asyncio.run(main())
