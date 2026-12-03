<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&height=190&text=Agnidrishti%20Ai&fontSize=34&fontColor=ffffff&fontAlignY=38&desc=Crafted%20with%20motion%20%26%20purpose&descAlignY=62&color=0:0F172A,50:312E81,100:7C3AED" width="100%" alt="Agnidrishti Ai" />

<img src="https://readme-typing-svg.demolab.com?font=Space+Grotesk&weight=600&size=20&pause=900&color=7C3AED&center=true&vCenter=true&width=760&height=45&lines=Modern+digital+experience;Responsive+design+%E2%80%A2+purposeful+motion;Built+by+Pruthvirajsinh+Makwana" alt="Animated project introduction" />

</div>

# AgniDrishti AI — SIH26162

India-focused AI-enabled GIS platform for detecting, classifying, and monitoring industrial fires and persistent thermal sources. It will combine NASA FIRMS, OpenStreetMap, land-cover, satellite imagery, and weather signals.

## Structure

```text
frontend/       React + TypeScript + Vite + Tailwind application
backend/        FastAPI API, GIS/data services, ML inference
data/           Raw and processed datasets (not committed)
models/         Versioned trained model artifacts (not committed)
scripts/        Repeatable ingestion and training jobs
docs/           Architecture and technical documentation
```

## Start the database (optional for the starter API)

```bash
copy .env.example .env
docker compose up -d db
```

Run the schema migration before starting the API:

```bash
alembic upgrade head
```

## Run backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r ..\requirements.txt
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` and `http://localhost:8000/api/v1/health`.

## Run frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`.

## NASA FIRMS configuration

Set the following variable in the root `.env` file before calling FIRMS:

```env
FIRMS_MAP_KEY=your_nasa_firms_map_key
```

The live endpoint is `GET /api/firms/hotspots`. It supports `source`, `state`, `bbox`, `start_date`, and `end_date` query parameters. For example:

```text
http://localhost:8000/api/firms/hotspots?source=VIIRS_NOAA20_NRT&state=gujarat
```

The provider supports the recent five-day Area API window. Date filters are applied to that returned window. Every provider CSV response is saved under `data/raw/firms/`, and normalized detections are inserted into Postgres with a latitude/longitude/acquisition-time/sensor uniqueness constraint.

## Weather enrichment

Every FIRMS record is enriched against Open-Meteo's closest hourly observation. Current-day records use the Forecast API; older acquisition dates use the Archive API. Weather provider failures leave the detection stored and set `weather_status` to `unavailable`.

```text
GET /api/weather?lat=22.5&lon=72.5
GET /api/firms/hotspots/1/weather
```

Weather responses are cached in `weather_observations` using a rounded coordinate and acquisition hour. To test one real detection and its enrichment after the database and `FIRMS_MAP_KEY` are configured:

```bash
python scripts/test_firms_weather.py
```

## OSM industrial context

Each FIRMS hotspot is queried only within its configured local radius (`OSM_CONTEXT_RADIUS_M=5000` by default). The Overpass query includes industrial, mining, energy, fuel, pipeline, and oil/gas-related tags. It uses the public Overpass endpoint first, retries HTTP 429 responses with exponential backoff, and then tries the fallback endpoint.

```text
GET /api/osm/context?lat=22.5&lon=72.5&radius=5000
GET /api/firms/hotspots/1/context
```

No OSM facilities are fabricated. A provider failure returns `osm_status: "unavailable"` and does not affect the FIRMS result. Successful Overpass queries, including valid empty results, are cached by rounded coordinates and radius in PostgreSQL.

```bash
python scripts/test_firms_osm_context.py
```

## ESA WorldCover land cover

The platform samples only the `Map` Cloud Optimized GeoTIFF layer from ESA WorldCover 2021 v200 at the hotspot coordinate; it does not classify WMS or RGB map imagery. WorldCover tiles are 3×3 degrees in EPSG:4326 and the required tile is downloaded once to `data/cache/worldcover/` and reused by nearby detections. The official [ESA WorldCover data-access page](https://esa-worldcover.org/en/data-access) documents the public v200 AWS bucket.

```text
GET /api/worldcover?lat=22.5&lon=72.5
GET /api/firms/hotspots/1/land-cover
GET /api/firms/hotspots/1/context
```

The final context endpoint includes both the nearest OSM industrial result and WorldCover code, name, tile, and derived flags. A tile failure returns `worldcover_status: "unavailable"` without affecting FIRMS persistence.

```bash
python scripts/test_worldcover_classes.py
```

## Sentinel-2 L2A evidence

Sentinel metadata is searched exclusively through the current [Copernicus Data Space STAC API](https://stac.dataspace.copernicus.eu/v1/). For each hotspot, the service searches the `sentinel-2-l2a` collection in a 3 km AOI and a ±7-day acquisition window, requests `eo:cloud_cover ≤ 30`, and retains the lowest-cloud scene. It stores scene metadata and asset URLs only; it does not download Sentinel products.

```text
GET /api/sentinel/search?lat=22.5&lon=72.5&date=2026-09-08
GET /api/firms/hotspots/1/satellite
```

`sentinel_status` is `available`, `no_scene`, or `unavailable`. Successful and no-scene STAC responses are cached using rounded coordinates, hotspot date, and search radius.

```bash
python scripts/test_firms_sentinel.py
```

## Industrial Facility Registry

The local registry merges PPAC refinery identity/capacity records, coordinate-bearing rows exported from the CEA power-station list, and named OSM industrial context. PPAC and CEA are marked verified; OSM-only records are not. The lookup always prioritizes a verified, coordinate-resolved facility over an OSM-only facility.

```text
GET /api/industrial/facilities
GET /api/industrial/nearest?lat=22.470&lon=70.060&radius=10000
GET /api/firms/hotspots/1/industrial-context
```

`data/industrial/ppac_refineries.json` is the curated PPAC identity seed. `data/industrial/cea_power_stations.csv` is an intentional ingestion template: add only CEA-exported rows with validated `latitude` and `longitude`. Blank coordinates remain `NULL`, retain their CEA provenance, and are excluded from all distance searches.

```bash
python scripts/test_industrial_registry.py
```

## Feature engine

`event_features` stores deterministic, inspectable feature snapshots for each detection. It reads only persisted FIRMS detections for recurrence and baseline calculation; no history is invented. The local recurrence radius defaults to `500m` and can be changed with `FEATURE_RECURRENCE_RADIUS_M`.

```text
GET /api/firms/hotspots/1/features
GET /api/firms/hotspots/1/context
```

```bash
python scripts/test_feature_engine.py
```

The script prints qualifying stored cases for persistent facility heat, isolated events, forest/cropland, and insufficient history. It reports a missing case instead of fabricating it.

## Classification engine

The initial classifier is deterministic `rules_v1`, not an ML model and not an accuracy claim. It calculates transparent class scores and uses configurable uncertainty gates.

```text
GET /api/firms/hotspots/1/classification
GET /api/firms/hotspots/1/context
```

Default configurable thresholds are: persistent `>=60`, transient `<=45`, high baseline deviation `>=60`, minimum winning score `45`, and minimum top-two margin `10`.

```bash
python scripts/test_classification_engine.py
```

The test prints actual stored examples for industrial fire, persistent industrial heat, mining heat, cropland burning, forest fire, and uncertain classes; absent cases are reported rather than synthesized.

## Risk and evidence

Risk is separate from the predicted class. Each `risk_assessments` record stores the classification confidence, persistence, baseline score, risk score/priority, deterministic reasons, action, and unavailable context sources.

```text
GET /api/firms/hotspots/1/risk
GET /api/firms/hotspots/1/evidence
GET /api/firms/hotspots/1/context
```

```bash
python scripts/test_risk_engine.py
```

## Thermal events

## Gemini / DeepSeek chatbot

Configure one provider only in root `.env`; keys are read by FastAPI and are never exposed to Vite:

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your_rotated_key
GEMINI_MODEL=gemini-2.0-flash
```

For DeepSeek use `AI_PROVIDER=deepseek`, `DEEPSEEK_API_KEY`, and `DEEPSEEK_MODEL`. Chat endpoints are `POST /api/chat` and `GET /api/firms/hotspots/{id}/ai-explanation`.

Raw FIRMS records remain immutable. Derived events group detections within `EVENT_CLUSTER_RADIUS_M=500` and a six-hour `EVENT_CLUSTER_TIME_WINDOW_HOURS`. Rebuild deletes only derived event rows and mappings, never FIRMS evidence.

```text
GET /api/events
GET /api/events/{event_id}
GET /api/events/{event_id}/detections
GET /api/events/{event_id}/context
GET /api/events/geojson
POST /api/events/rebuild
```

```bash
python scripts/test_event_clustering.py
```

## Current scope

The starter intentionally has no dashboard, mocked map data, or fabricated incident UI. The health endpoint and frontend shell are runnable foundations; data adapters, GIS models/migrations, and ML pipelines are reserved in their respective layers.

---

## 🎞️ Motion & design direction

This project combines responsive product design with purposeful motion, clear visual hierarchy, and interaction details that make the experience feel alive without compromising usability.

**Created by [Pruthvirajsinh Makwana](https://pruthvirajsinh.in)** · [Portfolio](https://pruthvirajsinh.in) · [GitHub](https://github.com/PruthvirajsinhMakwana)
