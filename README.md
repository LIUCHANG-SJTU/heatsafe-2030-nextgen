# HeatSafe 2030

**Evidence-driven Climate Intelligence Platform**

*An evidence-grounded AI platform for urban heat-risk intelligence, spatial analysis, and actionable climate adaptation planning.*

Live deployment: <https://heatsafe-2030.pages.dev/> · Research Validation Studio: `/#/research/validation`

---

## 1. Overview

HeatSafe 2030 is a production-deployed climate intelligence platform that turns public Earth-observation data, station observations, and reanalysis records into explained, evidence-bound decisions for one real 5 km × 5 km urban analysis area in Hangzhou (Xiaoshan, China).

The platform is built on one engineering thesis: **climate decisions deserve evidence, and trust is engineered, not asserted.** Every number shown in the interface must exist in a frozen, contract-validated data artifact; every AI answer must trace to verifiable records; every claim of capability is paired with a statement of its boundary — including published negative results.

## 2. Capabilities

| Module | Function |
| --- | --- |
| **Urban Heat Command Center** | A 400-grid map at 250 m resolution built from Landsat 9 thermal imagery, Sentinel-2 optical observations, and WorldPop 2026 demographics. Nine switchable analytical layers; per-grid diagnosis decomposed into hazard, exposure, vulnerability, and adaptive-capacity gap; priority actions bound to WHO and UN-Habitat public guidance. |
| **Heat Action Planner** | Deterministic work-window planning from frozen station observations (2023–2026 summers): window ranking, day-paired contrasts, historically cooler alternatives, and explicit boundaries — no WBGT, no forecasts, site-specific. Exports a self-contained Heat Action Brief. |
| **HeatSafe Copilot** | A dual-engine decision assistant: a deterministic engine produces every number and evidence item; an LLM layer only interprets verified results under a numeric-consistency gate and is refused the safety-critical paths. Out-of-domain questions, real-time requests, data-mutation instructions, and credential fishing are refused with coverage statements. |
| **Research Validation Studio** | The four-year GHCNh × ERA5-Land hourly calibration study behind the product: model comparison, bootstrap confidence intervals, day/night error structure, and the disclosed 2024 negative-transfer failure. |

## 3. Who it serves

- **City resilience and public-health officers** — a defensible, decomposable heat-risk picture with provenance on every figure.
- **Outdoor-work organizers and safety supervisors** (construction, delivery, events, training) — historical work-window evidence for scheduling, with boundaries stated in the same breath as the numbers.
- **Researchers and students** — a reproducible calibration study, frozen data contracts, and an honest failure case as teaching material.
- **Residents planning outdoor activity** — relative heat-risk context for one analyzed area, with clear statements of what the platform does not know.

## 4. Research use and reproducibility

- Calibration study: GHCNh Xiaoshan station × ERA5-Land, four summers (2023–2026), hourly pairs; 2023-trained constant-bias calibration reduces held-out summer MAE by 35.4 % (2025) and 35.7 % (2026); the 2024 negative-transfer result is published as a first-class failure case. Bootstrap CI95 on the 2025 advantage: [0.552, 0.604] °C.
- All research numbers are served from a frozen artifact (`frontend/public/research/research_dashboard_v1_1.json`) with SHA-pinned sources; the client validates the contract before rendering — the UI cannot display a number the artifact does not contain.
- Regeneration pipeline: `scripts/phase26/build_research_dashboard_v11.py` (artifact writes gated by `HEATSAFE_WRITE_STAC_CONTRACT=1`). Methodology: [docs/RISK_MODEL.md](docs/RISK_MODEL.md), [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- Decision workflow evaluation: an 80-case frozen benchmark with SHA-pinned cases and programmatic assertions ([`scripts/forgehacks/trust_benchmark.mjs`](scripts/forgehacks/trust_benchmark.mjs)); results committed with raw outputs.

## 5. Architecture

```
Browser (React 18 + MapLibre GL)
  ├─ Urban Heat Command Center · Heat Action Planner · Copilot drawer
  ├─ Research Validation Studio (lazy-loaded)
  └─ contract gate: validateDashboard() on the frozen research artifact
        │ HTTPS
Cloudflare Pages (static assets + per-branch Functions)
  └─ /api/* → guarded Function layer → Service Binding → Worker
        ├─ read-only demo/actions/agent endpoints (deterministic engine)
        └─ grounded-LLM interpretation (numeric-consistency gated)
Research pipeline (Python: xarray · pandas · GHCNh/ERA5-Land ingestion)
  └─ frozen artifact → shipped with the static build
```

The deterministic engine owns all scientific numbers; the LLM is never in the risk-scoring path; refusals and evidence-carrying answers render identically in both engines.

## 6. Getting started

Requirements: Node.js ≥ 20, Python ≥ 3.11 (backend), optionally a local Chrome for browser tests.

```bash
# Frontend (the deployed product)
cd frontend && npm install
npm run dev                 # dev server on :5173
npm test                    # 117 unit/component tests (vitest)
npm run build               # strict TypeScript + production build

# Offline mode (bundled fixtures, no backend required)
VITE_USE_FIXTURE=true npm run build && npm run preview

# Backend (full API + agent)
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000

# Browser end-to-end tests (system Chrome via playwright-core)
node scripts/forgehacks/e2e_v4.cjs
```

The deployed site reads the same frozen artifacts and APIs as this repository; `VITE_USE_FIXTURE=true` builds an offline-capable bundle for demonstration without network access.

## 7. Data sources and attribution

| Source | Role | Terms |
| --- | --- | --- |
| Landsat 9 (USGS) | Land surface temperature | public domain |
| Sentinel-2 (Copernicus) | NDVI, green fraction, water | free/open, Copernicus terms |
| WorldPop 2026 | Population and age structure | CC-BY 4.0 |
| ERA5-Land (Copernicus CDS) | Temporal heat context | Copernicus license, attribution |
| GHCNh station observations (NOAA NCEI) | Calibration truth source | U.S. Government work, public domain |

## 8. Scientific boundaries

Stated plainly, in the product as well as here:

- Risk scores are **relative within the analyzed area** — not mortality probabilities, health-outcome probabilities, or citywide absolute risk.
- The planner presents **historical case studies, not forecasts**; a historically cooler window does not establish safe working conditions.
- No WBGT or any occupational heat-stress index is computed; no worker-level exposure data exists in the system.
- Risk-model weights are documented design choices of the QA contract; sensitivity analysis is not claimed.
- The 2024 calibration failure (negative transfer) is disclosed, not hidden.
- Station statistics are site-specific (Xiaoshan) and not transferable to other urban areas.

## 9. Repository structure

```
frontend/        React application (src/{components,planner,agent,research,lib,i18n})
backend/         FastAPI service and deterministic scoring core
scripts/         Research pipeline, acquisition runners, benchmark and E2E harnesses
docs/            Methodology, data contracts, engineering notes
competition/     Public submission materials (evidence, disclosures, licenses, screenshots)
deliverables/    Packaged offline demonstration builds
data_derived/    Frozen derived datasets and manifests
```

## 10. License and contribution

Source code license: MIT (see [LICENSE](LICENSE) if present, or the repository default). Data licenses are listed in §7 and must be respected in any redistribution. Historical branches are preserved for research provenance; development starts from `main`.

---

*Maintained as the final release of the HeatSafe 2030 research program. For questions about the calibration methodology or the frozen artifacts, open an issue referencing `research_dashboard_v1_1.json`.*
