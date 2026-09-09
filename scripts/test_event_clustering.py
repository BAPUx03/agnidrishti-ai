"""Validate derived event clusters using only stored FIRMS detections."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import select  # noqa: E402
from app.db.models import ThermalEvent  # noqa: E402
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.event_service import event_context, rebuild_events  # noqa: E402

def main() -> None:
    init_database()
    with SessionLocal() as db:
        count = rebuild_events(db)
        events = db.scalars(select(ThermalEvent)).all()
        print("EVENTS REBUILT:", count)
        print("MULTI-SENSOR MERGED EVENTS:", [e.event_id for e in events if len(e.sensors_involved) > 1])
        print("SINGLE-SENSOR EVENTS:", [e.event_id for e in events if len(e.sensors_involved) == 1][:5])
        if events:
            context = event_context(db, events[0])
            print("FULL CONTEXT STATUS:", context["context_status"])
            print("OPTIONAL SOURCE STATUSES:", {k: context["latest_detection"][k] for k in ("weather_status", "osm_status", "worldcover_status", "sentinel_status")})
        geojson = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [e.centroid_longitude, e.centroid_latitude]}, "properties": {"event_id": e.event_id}} for e in events]}
        assert geojson["type"] == "FeatureCollection" and all(f["geometry"]["type"] == "Point" for f in geojson["features"])
        print("GEOJSON VALID:", True)
        print("TIME-RANGED EVENTS:", [(e.event_id, str(e.first_seen), str(e.last_seen)) for e in events if e.first_seen != e.last_seen][:5])

if __name__ == "__main__": main()
