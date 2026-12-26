# SUBMISSION — HeatSafe 2030 | Urban Climate Intelligence (V4.0 Climate Intelligence Edition)

> Track: **AI for Social Good** · Team: solo · Deployment: <https://heatsafe-2030.pages.dev/> · Repo: this repository (branch `competition/forgehacks-2026-heatsafe-v4`)

## Problem statement and target users

Extreme heat kills more people each year than any other weather hazard, and the burden concentrates on those who cannot move indoors: construction workers, couriers, event crews, outdoor trainees — and the city staff who must decide when their work happens. Two failures make existing tools useless for that decision:

1. **Risk maps without explanations.** A red pixel on a heatmap does not tell a city manager what drives the risk or whether the data behind it is trustworthy.
2. **"Hot today" without decision content.** Weather apps give a temperature; neither the app nor the manager can say which work window is *relatively* safer on real observed evidence, or what the AI that told them so actually saw.

Target users: city resilience and public-health officers, outdoor-work employers and safety supervisors, and residents planning outdoor activity in hot seasons.

## What HeatSafe 2030 does

A production-deployed, evidence-bound heat intelligence platform for a real 5 km × 5 km analysis area in Hangzhou (Xiaoshan), built on four public data sources:

| Source | Role |
|---|---|
| Landsat 9 thermal (100 m) | land surface temperature → 250 m grids |
| Sentinel-2 optical (10 m) | NDVI, green fraction, water fraction |
| WorldPop 2026 (100 m) | population and age structure |
| ERA5-Land + GHCNh station | temporal heat context, four-year calibration study |

**1 · Urban Heat Command Center.** A dark-themed, map-first dashboard: 400 production grids, 315 analyzable land cells, 9 switchable layers (risk, hazard, exposure, vulnerability, adaptive-capacity gap, population, LST, green, water), top-10 hotspots, per-grid diagnosis with weighted contribution bars and priority actions bound to WHO/UN-Habitat guidance references. Every number carries a QA contract (`M4C1_CANONICAL_QA_V1`).

**2 · Heat Action Planner (built for this hackathon).** The user picks a work scenario (construction / delivery / event / training), a summer year (2023–2026), and a work window (Beijing time). The planner reads *frozen* station-observation statistics — window means, peaks, hours ≥32 °C / ≥35 °C, day-paired contrasts — and returns a ranked comparison (2025: early morning 28.7 °C vs afternoon 33.1 °C mean), a relatively cooler alternative, general protective references, and an explicit boundary panel: *no WBGT, no forecasts, site-specific, refuses to render when data is missing*.

**3 · HeatSafe Copilot.** An evidence-bound AI decision assistant over the same data. Answers arrive with structured evidence cards (metric, value, source component) and map actions (select/highlight grids); every claim traces to a real record. An intent-guard layer (V4.1) routes questions correctly — single-grid explanations, planner windows from the frozen contract, honest refusals outside coverage — and the engine fails closed: it says what is missing instead of inventing weather or risk values. The planner hands it preset questions ("Explain the 13:00–17:00 work window in 2025…") with full structured context.

**4 · Research Validation Studio.** The scientific audit trail, public in the product: four-year (2023–2026) station × ERA5-Land hourly calibration study, model A/B/C comparison, bootstrap uncertainty intervals, day/night error analysis, and — deliberately — the **failure case**: 2024 calibration transferred negatively (August made worse, 46/93 summer days worse) and is shown as a first-class result, not hidden.

## Technical approach and how AI is used

- **Deterministic scoring core (no LLM in the risk path):** grid risk = 0.40·hazard + 0.25·exposure + 0.20·vulnerability + 0.15·adaptive-capacity gap, computed from measured quantities; scores are explicitly relative within the AOI, never "probability of death".
- **Dual-engine grounded AI (the AI component):** an LLM (GLM, operator-authorized) and a deterministic scientific engine work under one contract: the **deterministic engine produces every number, statistic, and evidence item**; the LLM only *interprets and explains verified results* under a hard **numeric-consistency gate** — any answer containing a number the engine did not produce is rejected and the verified deterministic rendering is shown instead (`answer_mode: PROVIDER_GROUNDED` vs `DETERMINISTIC_FALLBACK`, both truthfully labeled; `agent/status` reports the actual capability). The intent-guard layer routes each question to the right capability: single-grid questions get that grid's four-component decomposition (never batch filters), planner questions answer from the frozen occupational contract with structured context, out-of-domain questions (weather/forecasts/other cities) are refused with a coverage statement, safety-assessment questions state exactly which inputs are missing (real-time weather, WBGT, worker data), and fabrication/injection/data-mutation requests are refused — the LLM never sees those paths. Every answer carries a small, directly-supporting evidence list (≤10 items, each traceable); refusals carry zero evidence instead of substituting statistics.
- **Calibration science:** constant-bias model trained on 2023 (+1.2475 °C) cuts held-out summer MAE 35.4% on 2025 (1.657 → 1.071 °C) and 35.7% on 2026 (1.652 → 1.063 °C); bootstrap CI95 on the 2025 advantage [0.552, 0.604] °C; 2024 negative transfer disclosed. All numbers are computed from a frozen, contract-validated artifact (`research_dashboard_v1.1`, SHA-pinned sources) — the UI cannot display a number the contract does not contain.
- **Engineering quality:** 69 unit/component tests green; 23-check Chromium E2E (19 PASS / 0 FAIL / 3 offline-expected partials); TypeScript strict build; offline demo mode with fixture contract.

## How the solution creates real-world impact

- For **city officers**: a defensible, decomposable risk picture — every hotspot answer includes "why" (contribution bars) and "what to do" (guidance-bound actions).
- For **outdoor-work employers**: the planner turns *already-measured* summer data into concrete scheduling evidence — e.g., shifting an afternoon shift earlier corresponds to ~4.4 °C lower observed mean in 2025 — with the honesty that this is a historical case study, not a guarantee.
- For **trust**: the platform publishes its own failure (2024) and its own limits (no WBGT, site-specific, no forecasts). That is the product's thesis: heat decisions deserve evidence, and trust is engineered, not asserted.

## What was built during the hackathon (Dec 20–27, 2026)

HeatSafe 2030 existed before this hackathon (see `PRIOR_WORK_DISCLOSURE.md`). Everything in the **V4.0 · Climate Intelligence Edition** was built Dec 26–27, 2026 on branch `competition/forgehacks-2026-heatsafe-v4` (commits `802767c`, `b99b168`, and the docs commit — see `COMPETITION_DELTA.md` for full git evidence):

- **Heat Action Planner** — new module end to end (data layer, UI, tests, agent hand-off)
- **Dark climate-tech visual system** across the whole product + dark basemap palette
- **Urban Heat Command Center** hero with planner/agent/evidence entry points
- **English-default interface** (Chinese remains a first-class switch)
- **Visible fail-closed agent fallback** (offline errors now surface in the conversation)
- Full test/E2E evidence and this submission package

The prior core (risk pipeline, agent, research study, offline demo) is disclosed, unchanged in scientific substance, and still fully auditable in git history.

## Verification artifacts

- `SCIENTIFIC_EVIDENCE.md` — verified numbers with artifact provenance
- `COMPETITION_DELTA.md` — git evidence of hackathon-window work
- `PRIOR_WORK_DISCLOSURE.md` — honest history
- `FINAL_ACCEPTANCE_e2e.json` + `SCREENSHOTS/` — real browser evidence
- `LICENSE_AUDIT.md` — permissive-only dependency licenses
- `DEMO_SCRIPT_120S.md` / `DEMO_SCRIPT_180S.md` — video scripts matching the live product
