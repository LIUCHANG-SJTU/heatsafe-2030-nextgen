# HeatSafe Dashboard

M5A production dashboard built with React, TypeScript, Vite, MapLibre GL, and TanStack Query. The UI reads the frozen M4C1 data through FastAPI v1.

## Run locally

Terminal 1, from `backend/`:

```bash
../.venv/bin/uvicorn app.main:app --reload --port 8000
```

Terminal 2, from `frontend/`:

```bash
npm install
npm run dev
```

Set `VITE_API_BASE_URL` for a non-proxied API. Set `VITE_USE_FIXTURE=true` only for offline UI development; production defaults to `false` and never reads fixture data.
For a local backend on a non-default port, set `VITE_DEV_API_PROXY_TARGET=http://localhost:8010` when starting Vite.

## Checks

```bash
npm test
npm run build
```

Risk values are relative spatial scores within the selected 5 km x 5 km demo AOI, not mortality probabilities or citywide absolute forecasts. Water-dominated cells are shown on the map but have no risk score.

## Intelligence Agent

M5B adds a read-only HeatSafe Intelligence drawer. It calls `/api/v1/agent/status`, `/api/v1/agent/query`, and `/api/v1/agent/stream`; the browser never receives an LLM key. The Agent uses deterministic tools over the frozen M4C1 artifact and attaches Evidence IDs to quantitative claims. Scenario and counterfactual simulation are intentionally out of scope for M5B.

Configure an OpenAI-compatible provider only in the backend environment:

```bash
HEATSAFE_AGENT_PROVIDER=openai_compatible
HEATSAFE_AGENT_BASE_URL=https://provider.example/v1
HEATSAFE_AGENT_API_KEY=
HEATSAFE_AGENT_MODEL=...
```

Without these variables the dashboard remains fully usable and Agent requests use an explicit deterministic fallback.
