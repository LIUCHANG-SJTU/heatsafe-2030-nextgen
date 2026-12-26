# HeatSafe Dashboard

Production dashboard built with React, TypeScript, Vite, MapLibre GL, and TanStack Query. It reads spatial risk, policy simulation, action priority, and dual-engine agent endpoints from `/api/*`.

## Run locally

```bash
npm install
npm run dev
```

Set `VITE_API_BASE_URL` for a non-proxied API. Set `VITE_USE_FIXTURE=true` only for offline UI development; production defaults to `false` and never reads fixture data. For a local backend on a non-default port, set `VITE_DEV_API_PROXY_TARGET=http://localhost:8010`.

## Checks

```bash
npm test
npm run build
```

Risk values are relative spatial scores within the selected 5 km × 5 km analysis area, not mortality probabilities or citywide forecasts. Water-dominated cells are shown on the map without risk scores.

## Decision Agent

The read-only HeatSafe Decision Agent calls `/api/agent/status`, `/api/agent/query`, and `/api/agent/stream`. The browser never receives an LLM key; deterministic tools own every number and citation under a hard numeric-consistency gate.

Configure an Anthropic- or OpenAI-compatible provider exclusively in the backend/Worker environment:

```bash
HEATSAFE_LLM_PROTOCOL=anthropic
HEATSAFE_LLM_BASE_URL=https://provider.example
HEATSAFE_LLM_API_KEY=
HEATSAFE_LLM_MODEL=...
```

Without these secrets, the dashboard stays fully usable via the deterministic engine.
