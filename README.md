<div align="center">
  <img src="frontend/public/brand/logo.svg" alt="HeatSafe 2030 Logo" width="88" />
  <h1>HeatSafe 2030 · 热韧智行</h1>
  <p><strong>Evidence-Driven Urban Heat Resilience &amp; Decision Intelligence</strong><br />循证城市高温韧性诊断、多元人群政策推演与实时热环境监测平台</p>
  <p>
    <a href="https://heatsafe-2030.pages.dev/">Live Platform</a> ·
    <a href="https://heatsafe-2030.pages.dev/#/research/validation">Research Validation</a> ·
    <a href="https://heatsafe-2030.cyrus-ai-lab.workers.dev/api/capabilities">Open API Spec</a> ·
    <a href="DEPLOYMENT.md">Deployment Guide</a>
  </p>
</div>

---

## Why HeatSafe 2030 (First Principles)

Urban heat management fails when cities treat temperature as a single city-wide number, hide model uncertainty, or let unverified chatbots improvise policy advice. **From first principles**, trustworthy heat governance requires four non-negotiable properties:

| Industry Pain Point | How HeatSafe 2030 Solves It |
| :--- | :--- |
| **Averages hide micro-inequity** | 250 m spatial grid separating **seniors (65+)**, **children (0–14)**, **working-age commuters (15–64 proxy)**, and impervious vs. vegetated cells — never one blunt citywide average. |
| **Black-box risk weights** | **Policy Weight & Equity Lab** exposes every weight interactively, repainting the map live and computing **Spearman ρ**, Top-10 overlap, and exposed-population deltas via both UI and `POST /api/simulate`. |
| **AI hallucinations in public policy** | **Dual-Engine Grounded Agent**: deterministic tools own every number and `[E#]` citation; the AI layer only synthesizes verified results under a hard numeric-consistency gate, while safety/injection/fabrication queries refuse deterministically. |
| **Cherry-picked validation** | **Research Validation Studio** publishes 2025/2026 held-out calibration gains (~35% MAE reduction) **alongside the August 2024 negative-transfer failure**, bootstrap CIs, and time-zone corrections. |

> **Engineering rule:** Every displayed risk score traces to public Earth-observation data, every live weather reading stays isolated from the frozen archive, and every AI sentence passes programmatic numeric verification.

<p align="center">
  <a href="LICENSE">MIT License</a> ·
  <a href="SECURITY.md">Security Policy</a> ·
  <a href=".github/workflows/ci.yml">CI Pipeline</a>
</p>

---

## Core Capabilities

| Module | What It Solves | Key Evidence & Output |
| :--- | :--- | :--- |
| **Urban Heat Risk Atlas** | Unobstructed 400-cell MapLibre atlas (315 land, 85 water excluded) with 9 switchable analytical layers. | Landsat 9 thermal, Sentinel-2 canopy/water, WorldPop 2026 demographics, ERA5-Land context; GeoJSON export. |
| **Policy Weight & Equity Lab** | Lets city officers test priorities across **Balanced**, **Senior Care (65+)**, **Child Zones (0–14)**, **Commuters & Workers (15–64 proxy)**, and **Urban Canopy**. | Live map repaint, Spearman ρ rank stability, Top-10 overlap, exposed-population delta, printable **Policy Sensitivity Brief**. |
| **Urban Form Cooling Diagnostics** | Interactive scatter regression of green canopy cover vs. land surface temperature (LST) across all 315 land cells. | Live Pearson r, OLS slope per +10% green cover, morphology-tier comparison, click-to-locate on map. |
| **Live Weather Pulse** | Independent real-time Hangzhou Xiaoshan point telemetry via Open-Meteo (no key required) with graceful offline baseline fallback. | Air temperature, apparent temperature, humidity, wind, UV index, 24-hour outlook sparkline — strictly isolated from frozen archives. |
| **Heat Action & Commute Planner** | Compares four observed Beijing-time windows (2023–2026 summers) across **construction, delivery, commuting, events, and youth training**. | 32°C / 35°C threshold chart, day-paired contrasts, cooler alternatives, extreme-day counts, printable **Heat Action Brief**. |
| **Dual-Engine Grounded Agent** | Bilingual (`zh-CN` / `en`) decision copilot supporting Anthropic Messages API and OpenAI Chat Completions compatible AI models. | Hard numeric-consistency gate, cell-code aware (`R16-C13`), clickable `[E#]` evidence pills, deterministic safety/fabrication refusals. |
| **Research Validation Studio** | Four-summer (2023–2026) GHCNh × ERA5-Land hourly calibration study publishing successes **and** failures side by side. | Held-out MAE drops (~35% in 2025/2026), bootstrap 95% CIs, Beijing-time day/night audit, and the disclosed **August 2024 negative transfer**. |

---

## Architecture

```mermaid
flowchart LR
  subgraph Client["React 18 + MapLibre GL Frontend"]
    UI["Atlas · Policy Lab · Urban Form · Planner · Research"]
    LW["Live Weather Pulse (Open-Meteo)"]
    AG["Agent Side Dock"]
  end

  subgraph Edge["Cloudflare Pages + Worker Edge Layer"]
    PAGES["Pages Frontdoor (heatsafe-2030.pages.dev)"]
    API["REST & GeoJSON API (/api/*)"]
    SIM["Policy Weight Simulator (/api/simulate)"]
    GUARD["Deterministic Intent Guard + Numeric Gate"]
    LLM["Dual-Protocol LLM Layer (Anthropic / OpenAI)"]
  end

  subgraph Data["Open & Audited Data"]
    SAT["Landsat 9 · Sentinel-2 · WorldPop 2026 · ERA5-Land"]
    STN["GHCNh Hourly Station Records (2023–2026)"]
  end

  UI --> PAGES
  PAGES --> API
  PAGES --> SIM
  AG --> GUARD
  GUARD --> LLM
  LLM -. "Numeric-consistency check" .-> GUARD
  API --> SAT
  UI --> STN
  LW -. "Independent live feed" .-> UI
```

---

## Open API

The Cloudflare Worker exposes read-only municipal integration endpoints alongside the frontend:

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service status, dataset mode, grid count, and LLM availability. |
| `GET` | `/api/capabilities` | Machine-readable coverage, sources, licenses, and scientific boundaries. |
| `GET` | `/api/summary` | Study-area summary, weights, and temporal context. |
| `GET` | `/api/grids` | GeoJSON FeatureCollection with risk scores, H/E/V/A, canopy, LST, and age shares. |
| `GET` | `/api/grids/:id` | Full diagnostic payload for a single 250 m cell. |
| `GET` | `/api/actions/grid/:id` | Prioritized WHO / UN-Habitat-referenced actions for a cell. |
| `POST` | `/api/simulate` | Server-side sensitivity simulation returning Spearman ρ, overlap, and ranked cells. |
| `GET` | `/api/export/geojson` | Downloadable GeoJSON attachment. |
| `GET` | `/api/agent/status` | Live dual-engine status and registered tool list. |
| `POST` | `/api/agent/query` / `/stream` | Grounded JSON or SSE streaming decision agent. |

Example policy simulation request:

```bash
curl -X POST https://<your-worker-url>/api/simulate \
  -H "Content-Type: application/json" \
  -d '{"hazard":28,"exposure":18,"vulnerability":36,"adaptive":18,"elderly":80,"children":15,"working":5,"limit":10}'
```

---

## Scientific Boundaries

Stated openly inside both the interface and API:

- Risk scores represent **relative spatial ranking inside the analyzed 5 km × 5 km area** — never mortality probabilities, morbidity forecasts, or citywide absolute risk.
- Working-age share (`15–64`) in the Policy Lab is the **residential WorldPop demographic complement**, not measured daytime commuter inflow.
- Live Open-Meteo telemetry is an **independent point reference** — separate from the frozen satellite and station calibration archive.
- Work-window statistics reflect **historical observations, not forecasts**, with no WBGT, humidity, or radiation stress index and no worker-level exposure data.
- Green-cover vs. surface-temperature trends report **observational correlation**, not guaranteed cooling effects after planting.
- The **August 2024 calibration negative transfer** is retained and analyzed openly alongside the 2025/2026 held-out gains.

---

## Quick Start

```bash
# 1. Frontend development & tests
cd frontend
npm install
npm test                  # 124 unit & component tests (Vitest)
npm run build             # Strict TypeScript check + production bundle

# 2. Offline demo build (bundled Hangzhou data, no backend needed)
VITE_USE_FIXTURE=true npm run build && npm run preview

# 3. Unified Cloudflare Worker + Frontend deployment
cd ../deployment/cloudflare-worker
npm install
npm run typecheck
npm run dry-run
# Configure encrypted secrets (never commit keys):
#   npx wrangler secret put HEATSAFE_LLM_API_KEY
#   npx wrangler secret put HEATSAFE_LLM_BASE_URL
#   npx wrangler secret put HEATSAFE_LLM_MODEL
#   npx wrangler secret put HEATSAFE_LLM_PROTOCOL
npm run deploy
```

See [deployment/cloudflare/README_DEPLOY.md](deployment/cloudflare/README_DEPLOY.md) for full account-switching and secret-rotation guidance.

---

## Data Sources & Attribution

| Source | Role | Terms |
| :--- | :--- | :--- |
| **Landsat 9** (USGS) | Land surface temperature | Public domain |
| **Sentinel-2** (Copernicus) | NDVI, green fraction, water mask | Free & open (Copernicus terms) |
| **WorldPop 2026** | Population counts & age structure | CC-BY 4.0 |
| **ERA5-Land** (Copernicus CDS) | Regional temporal heat severity | Copernicus license |
| **GHCNh** (NOAA NCEI) | Hourly validation station records | Public domain |
| **Open-Meteo** | Optional live ambient point reference | Open weather API |

---

## Repository Layout

```text
.github/workflows/ci.yml      Automated CI (frontend tests/build + Worker typecheck/dry-run)
backend/                      FastAPI service & scientific risk engine (Anthropic/OpenAI adapters)
data/                         Canonical data layout (raw, interim, derived, processed, provenance, manual)
deployment/cloudflare-worker/ Production Cloudflare Worker (API, policy simulator, AI guard)
deployment/pages-frontdoor/   Cloudflare Pages Service Binding frontdoor (_routes.json)
deployment/cloudflare/        Deployment guide & secret setup checklist
docs/                         Architecture, Open API reference, risk model & data-source contracts
frontend/                     React 18 + MapLibre GL web application (tests, brand assets, UI)
research/                     Reproducible station × ERA5-Land hourly calibration package
scripts/                      Guard sync helper, fixture builder, local launcher & smoke probe
```

---

*Built for equitable, evidence-grounded urban climate adaptation. Source code licensed under MIT; upstream Earth-observation datasets retain their respective licenses above.*
