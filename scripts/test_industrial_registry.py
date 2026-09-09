"""Exercise registry lookup in the Jamnagar refinery and a user-supplied power-plant area."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.db.models import IndustrialFacility  # noqa: E402
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.industrial_registry_service import import_official_registry, nearest_facility  # noqa: E402


async def report(label: str, lat: float, lon: float) -> None:
    with SessionLocal() as db:
        result = await nearest_facility(db, lat, lon, 10_000)
    print(label, result.model_dump_json())


async def main() -> None:
    init_database()
    with SessionLocal() as db:
        created, unresolved = import_official_registry(db)
        unresolved_rows = db.query(IndustrialFacility).filter(IndustrialFacility.latitude.is_(None), IndustrialFacility.longitude.is_(None)).count()
    print(f"Imported {created} official records; unresolved in this run: {unresolved}; unresolved in registry: {unresolved_rows}")
    # Area test coordinates only; this script never inserts them as facility coordinates.
    await report("Jamnagar refinery area", 22.470, 70.060)
    # Replace these area coordinates with a power-station coordinate from an official CEA export when available.
    await report("Power-station area test", 22.840, 69.730)


if __name__ == "__main__":
    asyncio.run(main())
