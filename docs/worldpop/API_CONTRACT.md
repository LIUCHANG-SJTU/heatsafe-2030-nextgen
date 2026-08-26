# WorldPop API v2 Contract Used by HeatSafe M1

Snapshot source: `https://api.worldpop.org/v2/openapi.json`

Snapshot SHA-256: `5105b4398028695c5c3f43154dabce4858b969e90699b11ddc64d5209e174277`

The snapshot was retrieved for M1 on 2026-08-25. Runtime responses are retained separately because the OpenAPI result objects are intentionally generic objects.

## Confirmed API identity

- API title: WorldPop Geospatial API
- API version: 2.0.0
- Declared data source: WorldPop Global 2 Population Data, 2015-2030
- Declared API license: Creative Commons Attribution 4.0
- Base URL used by HeatSafe: `https://api.worldpop.org/v2`
- `X-API-Key` is optional in the endpoint schema.

The API contract does **not** identify its data as Hub record `80688`, R2025A v1, or DOI `10.5258/SOTON/WP00841`. HeatSafe therefore does not attach that Hub provenance to API-derived artifacts.

## Endpoints used

### `POST /agesex`

Required request fields:

- `geojson`: GeoJSON Polygon or MultiPolygon in WGS84
- `year`: one of 2015 through 2030

Optional fields used by M1:

- `sex`: `both`
- `resolution`: `100m`

`age_range` is omitted so M1 can parse the complete returned pyramid and aggregate explicit API age classes locally.

### `POST /population`

Used once for the whole pilot-area conservation audit. It accepts the same required `geojson` and `year` fields and `resolution=100m`.

### `GET /tasks/{task_id}`

Used to poll both task types. Confirmed lifecycle values documented by the API include pending, received, started, progress, success, failure, and retry. HeatSafe treats status case-insensitively and stops on success or failure.

## Confirmed task submission fields

- `task_id`
- `status`
- `message`
- `check_url`

## Confirmed task status fields

- `task_id`
- `status`
- `progress` (optional)
- `stage` (optional)
- `result` (present on success)
- `error` (present on failure)

The schema deliberately types `result` as a generic object. Fields such as `agesex_pyramid`, `total_population`, `data_source`, and age-class labels must be confirmed by a retained live response before the 100-grid run.

## Asynchronous behavior

Submission returns a task ID. M1 polls the task endpoint using exponential backoff with jitter, a maximum attempt count derived from timeout, and a persistent request budget. Every HTTP call is counted, including polling and retry attempts.

Anonymous limits displayed by the official API application at retrieval time are 1,000 requests/day and 50,000 km2/request. HeatSafe uses a configurable lower daily ceiling and stops with a resumable checkpoint before exhausting it.

## Confirmed by retained Stage 1 live response

- Result keys: `agesex_pyramid`, `total_population`, `area_km2`, `data_year`, `data_source`, `age_range`, `sex`, `resolution`, `processing_time_ms`
- Age classes: `00`, `01`, `05`, `10`, then five-year classes through `90`
- API-returned source string: `worldpop_R2025A_2026_100m`
- An unfiltered `agesex` result contains the full pyramid and total population.

The returned R2025A string is retained exactly as API evidence. It still does not establish Hub id `80688`, version `v1`, or DOI `10.5258/SOTON/WP00841`.

## Still unconfirmed

- Boundary/pixel inclusion behavior used for polygon totals
- Whether task polling consumes the displayed anonymous quota
- Server-side cache and task-result retention duration
