# Architecture

```text
User request
    |
    v
Structured Planner / Router
    |
    +--> climate adapter (ERA5-Land)
    +--> thermal adapter (Landsat ST)
    +--> population adapters (WorldPop)
    +--> green-capacity adapter (Sentinel-2 NDVI)
    |
    v
Deterministic grid alignment and risk engine
    |
    v
Deterministic intervention rules (post-M0)
    |
    v
Verifier: evidence, missingness, unsupported claims, scenario language
    |
    v
Evidence-backed API response
```

M0 uses `DeterministicPlanner` to exercise the exact structured `AnalysisPlan` schema without calling an LLM. A future provider adapter may populate the same schema using `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL`. Provider-specific SDK objects must not cross this boundary.

Risk scores never come from an LLM. The verifier may review narrative output later, but deterministic checks remain authoritative for missing evidence and scenario disclaimers.

## Grid contract

The target production grid is 250 m × 250 m in a locally appropriate projected CRS. M0 geometry is a synthetic GeoJSON test grid and must not be used for area-accurate analysis. Real raster processing must:

1. preserve each raw CRS and transform metadata;
2. select a documented analysis CRS;
3. distinguish intensive variables (temperature, NDVI) from extensive counts (population);
4. use appropriate resampling/aggregation for each variable;
5. record transformations in processed provenance.

## API

- `GET /health`
- `GET /api/v1/grids`
- `GET /api/v1/grids/{grid_id}`
- `POST /api/v1/analyze`
- `POST /api/v1/scenario`

All M0 responses identify `FIXTURE` mode. Scenario responses describe sensitivity estimates and explicitly reject causal interpretation.

## M1 WorldPop boundary

M1 adds `WorldPopAdapter` with an implemented asynchronous API backend and a non-downloading raster stub. The API client treats submission, polling, and retry calls as quota-consuming; it persists stable request hashes, task IDs, successful raw responses, daily budget, and checkpoint state.

Pilot cells are generated as exact 250 m polygons in centroid-derived UTM `EPSG:32651`, then transformed to WGS84 for API requests. A complete analysis using REAL WorldPop population is labeled `MIXED`, never REAL.

## M3A Sentinel-2 boundary

M3A reuses the bounded STAC/COG architecture while keeping categorical and
continuous raster semantics separate. B04/B08 are scaled to physical
reflectance and continuously aligned to a fixed 10 m analysis raster. SCL is
aligned with nearest-neighbor only. Grid statistics use polygon/raster overlap,
not centroids, and are then joined by canonical `grid_id`.

Scene observation quality and vegetation eligibility are separate masks. The
resulting REAL vegetation artifact feeds a deterministic Adaptive Capacity
proxy, while `model_status=PRELIMINARY_HEURISTIC` prevents REAL data provenance
from being mistaken for validation of the risk model.

## M3B shared temporal context

CDS acquisition runs only in `scripts/run_m3b_era5.py`; API requests never
download climate data. One cached ERA5-Land point supplies a shared
`ERA5TemporalContext`. Each grid references its `temporal_context_id` and keeps
its Landsat-derived spatial heat score. The full REAL gate is derived from
population, vulnerability, spatial heat, vegetation, and temporal component
modes rather than request flags.
