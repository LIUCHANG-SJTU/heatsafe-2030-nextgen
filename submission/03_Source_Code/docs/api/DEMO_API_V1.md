# HeatSafe Demo API v1

The frozen M4C production artifact is served from three read-only endpoints:

- `GET /api/v1/demo` returns metadata, methods, weights, quality, and summary without grid geometry.
- `GET /api/v1/demo/grids` returns a WGS84 GeoJSON `FeatureCollection` with all 400 cells and compact map properties.
- `GET /api/v1/demo/grids/{grid_id}` returns the complete cell record, component contributions, methods, quality, provenance references, and shared temporal context.

`api_version` is `v1`, `data_mode` is derived from the source components, and `risk_scope` is always `RELATIVE_WITHIN_DEMO_AOI`. A `NON_URBAN_WATER` cell is retained for mapping but has `risk_score: null` and is excluded from hotspot ranking. Unavailable values are JSON `null`; NaN and Infinity are never valid responses.
