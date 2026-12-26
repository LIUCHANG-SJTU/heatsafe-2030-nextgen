# HeatSafe 2030 | Urban Climate Intelligence

**Detect. Explain. Protect.** — Evidence-driven AI for heat-resilient cities (V4.0 · Climate Intelligence Edition).

Live: <https://heatsafe-2030.pages.dev/> · Research studio: `/#/research/validation` · Competition materials: [`competition/forgehacks-2026/`](competition/forgehacks-2026/)

## What this is

A production-deployed urban heat intelligence platform for a real 5 km × 5 km Hangzhou (Xiaoshan) analysis area:

- **Urban Heat Command Center** — 400 production grids at 250 m from Landsat 9 thermal, Sentinel-2 optical, and WorldPop 2026 demographics; 9 map layers; per-grid diagnosis decomposed into hazard / exposure / vulnerability / adaptive-capacity gap with guidance-bound priority actions.
- **Heat Action Planner** — deterministic work-window planning from *frozen* station observations (2023–2026 summers): window ranking, paired-day contrasts, relatively cooler alternatives, explicit limitations (no WBGT, no forecasts, site-specific).
- **HeatSafe Copilot** — a grounded AI agent over the same API: streaming answers with structured evidence cards and map actions; fail-closed when evidence is missing.
- **Research Validation Studio** — the four-year GHCNh × ERA5-Land calibration study behind the product, including the disclosed 2024 negative-transfer failure. See [`competition/forgehacks-2026/SCIENTIFIC_EVIDENCE.md`](competition/forgehacks-2026/SCIENTIFIC_EVIDENCE.md).

## Quickstart

```bash
# frontend (the deployed product)
cd frontend && npm install
npm run dev                # dev server on :5173; set VITE_DEV_API_PROXY_TARGET for a local backend
npm test                   # 69 unit/component tests (vitest)
npm run build              # strict tsc + production build

# offline competition demo (bundled fixtures, no backend needed)
cd frontend && VITE_USE_FIXTURE=true npm run build && npm run preview

# browser E2E (uses system Chrome via playwright-core; self-managed server)
node scripts/forgehacks/e2e_v4.cjs
```

Backend (full API + agent): `cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000`. Research pipeline reproduction: `docs/next-gen/` and `scripts/phase26/build_research_dashboard_v11.py` (writes only with `HEATSAFE_WRITE_STAC_CONTRACT=1`).

Honesty contract: risk scores are **relative within the analysis area**, the planner shows **historical case studies, not forecasts**, and every research number must exist in the frozen, contract-validated artifact — the UI cannot invent data.

---

# HeatSafe 2030

## Run Dashboard
## Run Dashboard

Start the API from `backend/` with `../.venv/bin/uvicorn app.main:app --reload --port 8000`, then start the frontend from `frontend/` with `npm install && npm run dev`. Open the Vite URL shown in the terminal. The dashboard consumes the frozen API v1 production artifact; it does not recompute M4C analysis in the browser.

M5B adds the optional read-only HeatSafe Intelligence Agent. See [docs/AGENT_DEMO_SCRIPT.md](docs/AGENT_DEMO_SCRIPT.md) for the grounded demo flow. Scenario simulation remains reserved for M5C.

For the competition production path, build the root `Dockerfile`. It serves the
React dashboard and FastAPI API from one origin and requires no database. See
[ENVIRONMENT.md](ENVIRONMENT.md) and [DEPLOYMENT.md](DEPLOYMENT.md).

**AI Agent for Urban Heat Resilience**

HeatSafe 2030 is a decision-support system for evidence-backed urban heat risk analysis. M1 adds REAL WorldPop population, M2 adds REAL Landsat Surface Temperature, M3A adds REAL Sentinel-2 vegetation, and M3B adds a REAL shared ERA5-Land temporal context for a bounded Hangzhou engineering pilot.

> With all four real modes explicitly selected, source data mode is **REAL**. Model status remains **PRELIMINARY_HEURISTIC**. This pilot must not be presented as representative of Hangzhou.

## M0 scope

- 100 deterministic 250 m-style fixture grid cells in a small Hangzhou pilot bounding box
- Robust normalization and the preliminary H/E/V/A additive risk score
- Temperature-delta scenario calculation
- Sidecar provenance metadata with SHA-256 checksum
- Adapter contracts for ERA5-Land, Landsat ST, WorldPop, WorldPop Age/Sex, and Sentinel-2 L2A
- FastAPI health, grid, analysis, and scenario endpoints
- Structured Planner and Verifier boundaries; no LLM calls in M0

## Run

Python 3.11 or newer is required. The current development environment uses Python 3.13.

```bash
cd /home/liuchang/Projects/heatsafe-2030
python3 -m venv .venv
.venv/bin/pip install -e './backend[m1,m2,m3b,test]'
.venv/bin/python scripts/generate_fixture.py
cd backend
../.venv/bin/python -m pytest
../.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation: `http://127.0.0.1:8000/docs`

For the standard two-process local demo, run `scripts/run_local_demo.sh`. It refuses to
silently switch ports when 8000 is already occupied; use `HEATSAFE_BACKEND_PORT` and
`VITE_DEV_API_PROXY_TARGET` only as explicit overrides.

## Important limitations

- The risk equation is a preliminary transparent heuristic, not a validated scientific or causal model.
- Scenario output is a sensitivity estimate, not a causal prediction.
- M0 used no LLM. The current Agent can use an optional server-side provider;
  facts, numeric claims, Evidence validation and deterministic fallback remain
  controlled by HeatSafe.
- M1 WorldPop values are estimated population, not exact registrations.
- The 6.729% grid/whole-area conservation difference is reported without scaling.
- M2 Landsat LST is a single surface-temperature snapshot, not air temperature or a complete temporal heat hazard.
- M3A Adaptive Capacity is a vegetation-coverage proxy built from real observations, not a validated complete urban capacity metric.
- M3B ERA5-Land is one shared 0.1-degree temporal context and does not create 250 m meteorological detail.
- `pilot_v1` is an engineering regression AOI, not a representative Hangzhou sample.

## M1 live acquisition

The completed artifacts are cached. Re-running the stages should make zero HTTP calls:

```bash
.venv/bin/python scripts/run_m1_worldpop.py --stage 1
.venv/bin/python scripts/run_m1_worldpop.py --stage 5
.venv/bin/python scripts/run_m1_worldpop.py --stage 100
```

Every HTTP call is counted against a persistent daily budget. The runner stops with a checkpoint on budget exhaustion, HTTP 429, bounded 5xx retry failure, timeout, or response-schema failure.

## M2 live acquisition

Run the bounded stages independently. All STAC responses and pilot COG windows are
cached, so the final replay should report zero network raster reads:

```bash
.venv/bin/python scripts/run_m2_landsat.py --stage stac
.venv/bin/python scripts/run_m2_landsat.py --stage qa
.venv/bin/python scripts/run_m2_landsat.py --stage all
```

To analyze with both real artifacts, explicitly send:

```json
{
  "population_mode": "real",
  "temperature_mode": "real"
}
```

The API fails closed if either requested artifact is incomplete or unavailable.

## M3A live acquisition

Run the bounded Sentinel stages independently. STAC results, product metadata,
and pilot raster windows are cached:

```bash
.venv/bin/python scripts/run_m3a_sentinel2.py --stage stac
.venv/bin/python scripts/run_m3a_sentinel2.py --stage scl
.venv/bin/python scripts/run_m3a_sentinel2.py --stage all
```

To select all available real components explicitly, send:

```json
{
  "population_mode": "real",
  "temperature_mode": "real",
  "vegetation_mode": "real",
  "temporal_mode": "real"
}
```

## M3B live acquisition

CDS acquisition is an offline engineering workflow. API requests never download
climate data. Bounded point artifacts are cached after their first retrieval:

```bash
.venv/bin/python scripts/run_m3b_era5.py --stage smoke
.venv/bin/python scripts/run_m3b_era5.py --stage baseline
.venv/bin/python scripts/run_m3b_era5.py --stage event
.venv/bin/python scripts/run_m3b_era5.py --stage all
```

See [docs/RISK_MODEL.md](docs/RISK_MODEL.md), [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md), and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
