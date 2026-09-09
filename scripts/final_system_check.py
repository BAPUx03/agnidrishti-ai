"""Non-destructive live readiness check; PASS/FAIL/WARNING never creates fake data."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import httpx

BASE = os.getenv("AGNIDRISHTI_API_URL", "http://127.0.0.1:8000")
def check(name, path, required=False):
    try:
        r=httpx.get(BASE+path, timeout=20); label="PASS" if r.is_success else ("FAIL" if required else "WARNING")
        print(f"{label:7} {name}: HTTP {r.status_code}"); return r.json() if r.is_success else None
    except Exception as e: print(f"{'FAIL' if required else 'WARNING':7} {name}: {e}"); return None
def main():
    health=check("system data sources","/api/system/data-sources",True)
    events=check("event API","/api/events") or []
    geo=check("event GeoJSON","/api/events/geojson")
    if geo and geo.get("type")!="FeatureCollection": print("FAIL    GeoJSON: invalid feature collection")
    if not events: print("WARNING no stored events; run POST /api/firms/sync with FIRMS_MAP_KEY")
    else:
        eid=events[0]["event_id"]
        for name,path in (("event context",f"/api/events/{eid}/context"),("event detections",f"/api/events/{eid}/detections")): check(name,path)
    if health:
        for name,status in health.get("sources",{}).items(): print(f"{'PASS' if status in ('available','configured') else 'WARNING':7} {name}: {status}")
if __name__=="__main__": main()
