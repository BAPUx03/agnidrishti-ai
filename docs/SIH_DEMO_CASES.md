# SIH demo cases

This repository intentionally contains no fabricated hotspot/event IDs. Run a real sync and use `GET /api/events` to populate this sheet before the demo.

| Case | Current real event ID | Evidence required |
|---|---|---|
| Refinery / persistent source | Not available until live sync | `persistent_industrial_heat`, verified facility, persistence score |
| Sudden industrial anomaly | Not available until live sync | `industrial_fire`, positive baseline deviation |
| Mining/static source | Not available until live sync | `mining_static_heat`, OSM mining context |
| Agricultural burning | Not available until live sync | `agricultural_burning`, WorldCover cropland |
| Forest/wildfire | Not available until live sync | `forest_wildfire`, WorldCover tree cover |
| Uncertain review | Not available until live sync | `uncertain` / low confidence event |

For every available case record the event ID, centroid coordinates, classification/confidence, persistence, baseline deviation, risk, nearest facility, land cover, and `risk_evidence.risk_reasons` from `GET /api/events/{event_id}/context`.
