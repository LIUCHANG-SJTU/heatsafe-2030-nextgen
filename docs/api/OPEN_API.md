# HeatSafe 2030 · Open API Reference

Production origin: `https://heatsafe-2030.pages.dev` (direct Worker origin: `https://heatsafe-2030.cyrus-ai-lab.workers.dev`).

All endpoints are read-only except `POST /api/simulate` (stateless sensitivity calculation) and `POST /api/agent/*` (evidence-grounded Q&A).

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Service status, dataset mode, grid count, and AI availability. |
| `GET` | `/api/capabilities` | Machine-readable area coverage, data sources, licenses, and scientific boundaries. |
| `GET` | `/api/summary` | Study-area summary metrics, baseline weights, and temporal heat context. |
| `GET` | `/api/grids` | GeoJSON FeatureCollection of all 400 × 250 m cells (`risk_score`, `H/E/V/A`, canopy, LST, age shares). |
| `GET` | `/api/grids/:id` | Full diagnostic payload and provenance metadata for one cell. |
| `GET` | `/api/actions/grid/:id` | Prioritized WHO / UN-Habitat-referenced actions for a land cell. |
| `GET` | `/api/actions/hotspots?limit=5` | Top priority hotspots with leading action family. |
| `POST` | `/api/simulate` | Stateless policy weight simulation returning `spearman_rho`, `top10_overlap`, exposed population deltas, and ranked cells. |
| `GET` | `/api/export/geojson` | Downloadable GeoJSON attachment (`heatsafe-hangzhou-xiaoshan.geojson`). |
| `GET` | `/api/agent/status` | AI engine readiness and tool registry. |
| `POST` | `/api/agent/query` | Single-turn or multi-turn grounded JSON decision response. |
| `POST` | `/api/agent/stream` | Server-Sent Events (`request`, `status`, `tool`, `evidence`, `token`, `done`). |

## Example: Policy Weight Simulation

```bash
curl -X POST https://heatsafe-2030.pages.dev/api/simulate \
  -H "Content-Type: application/json" \
  -d '{"hazard":28,"exposure":18,"vulnerability":36,"adaptive":18,"elderly":80,"children":15,"working":5,"limit":10}'
```

## Error Handling

- Malformed JSON or invalid parameters return HTTP `422` with `{"detail": "..."}`.
- Unknown routes under `/api/*` or missing cell IDs return HTTP `404` JSON.
- Every response carries `x-request-id` for structured observability tracing.
