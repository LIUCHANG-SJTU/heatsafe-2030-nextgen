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

## Checks

```bash
npm test
npm run build
```

Risk values are relative spatial scores within the selected 5 km x 5 km demo AOI, not mortality probabilities or citywide absolute forecasts. Water-dominated cells are shown on the map but have no risk score.
