# HeatSafe 2030 · Deployment Guide

## Production Architecture

HeatSafe 2030 runs on **Cloudflare Workers + Pages** as a single unified, zero-database edge deployment:

```mermaid
flowchart LR
  User["Browser / Municipal Client"] --> Pages["Cloudflare Pages<br/>(heatsafe-2030.pages.dev)"]
  Pages -- "Service Binding: HEATSAFE<br/>(/health, /api/*)" --> Worker["Cloudflare Worker<br/>(heatsafe-2030.cyrus-ai-lab.workers.dev)"]
  Worker --> Data["Bundled Open Spatial Archive<br/>(400 × 250 m cells)"]
  Worker --> Assets["Static Calibration Archive<br/>(/research/calibration.json)"]
  Worker --> LLM["Dual-Protocol LLM Gateway<br/>(Anthropic Messages / OpenAI Chat)"]
  User -. "Direct public telemetry" .-> Meteo["Open-Meteo Live Feed"]
```

- **Frontend (Pages)**: Serves the production React + MapLibre GL bundle (`deployment/pages-frontdoor/public/`, built from `frontend/dist/`) with `_routes.json` routing `/health` and `/api/*` directly to the Worker via Service Binding `HEATSAFE`.
- **Backend (Worker)**: `deployment/cloudflare-worker/` exposes REST/GeoJSON endpoints, the server-side policy simulator (`POST /api/simulate`), and the dual-engine grounded decision agent with a hard numeric-consistency gate.
- **Observability**: `observability.enabled` and `traces.enabled` are turned on in `wrangler.jsonc`, emitting structured JSON request logs with `x-request-id`.
- **Secrets**: Upstream LLM credentials are stored exclusively as encrypted Cloudflare Worker secrets — never in Git or frontend bundles.

## Live Endpoints

| Surface | URL |
| :--- | :--- |
| Public web platform | https://heatsafe-2030.pages.dev/ |
| Research Validation Studio | https://heatsafe-2030.pages.dev/#/research/validation |
| Worker API origin | https://heatsafe-2030.cyrus-ai-lab.workers.dev |
| Health check | `GET /health` |
| Machine-readable capabilities | `GET /api/capabilities` |
| Study summary | `GET /api/summary` |
| 250 m grid GeoJSON | `GET /api/grids` |
| Single-cell diagnostics | `GET /api/grids/:id` |
| Cell & hotspot action plans | `GET /api/actions/grid/:id` · `GET /api/actions/hotspots` |
| Policy weight simulation | `POST /api/simulate` |
| GeoJSON export | `GET /api/export/geojson` |
| Decision agent | `GET /api/agent/status` · `POST /api/agent/query` · `POST /api/agent/stream` |

## Deploy to Cloudflare

```bash
# 1. Verify tests & build frontend
cd frontend
npm ci
npm test
npm run build

# 2. Sync guard & verify Worker bundle
cd ../deployment/cloudflare-worker
npm ci
npm run sync:guard
npm run typecheck
npm run dry-run

# 3. Configure encrypted secrets (one-time)
npx wrangler secret put HEATSAFE_LLM_API_KEY
npx wrangler secret put HEATSAFE_LLM_BASE_URL
npx wrangler secret put HEATSAFE_LLM_MODEL
npx wrangler secret put HEATSAFE_LLM_PROTOCOL

# 4. Deploy Worker
npm run deploy

# 5. Stage frontend dist and deploy Pages frontdoor
cd ../pages-frontdoor
# Copy ../../frontend/dist/* into ./public/ (preserving ./public/_routes.json)
../cloudflare-worker/node_modules/.bin/wrangler pages deploy public \
  --project-name heatsafe-2030 --branch main
```

See [deployment/cloudflare/README_DEPLOY.md](deployment/cloudflare/README_DEPLOY.md) for account-switching and secret-rotation details.

## Optional Container Fallback

A standalone FastAPI + React container build remains available via the root `Dockerfile`:

```bash
docker build -t heatsafe-2030 .
docker run --rm -p 8010:8010 --env-file deployment/.env heatsafe-2030
```

## Production Verification Checklist

- Confirm `/health` returns `{"status":"ok","llm_enabled":true,...}`.
- Confirm `/api/capabilities`, `/api/summary`, and `/api/grids` respond `200` with clean JSON.
- Confirm `POST /api/simulate` returns `spearman_rho`, `top10_overlap`, and ranked cells (and `422` on malformed JSON).
- Confirm `POST /api/agent/query` passes numeric validation (`PASS`) and deterministically refuses injection/fabrication prompts.
- Confirm `POST /api/agent/stream` emits SSE frames ending with `event: done`.
- Confirm zero API keys exist in tracked files (`git grep` check).
