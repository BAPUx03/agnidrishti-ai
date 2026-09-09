# API sources

- NASA FIRMS Area API: thermal detections; requires `FIRMS_MAP_KEY`.
- Open-Meteo: weather; keyless.
- Overpass/OSM: local industrial context; keyless with fallback.
- ESA WorldCover v200: cached Map COG sampling; keyless.
- Copernicus Data Space STAC: Sentinel-2 L2A scene metadata; keyless for catalogue search.

Provider failure is persisted/shown as unavailable; no synthetic provider values are used.
