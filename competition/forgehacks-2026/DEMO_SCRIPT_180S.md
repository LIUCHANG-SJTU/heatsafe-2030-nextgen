# DEMO SCRIPT — 180 seconds (ForgeHacks submission video, extended cut)

> ≈400 words ≈ 2:50. Same shot order as 120s with expanded science + architecture beats. Every number must be read live from the running product.

## Shot list

| # | Time | Screen | Narration |
|---|---|---|---|
| 1 | 0:00–0:15 | Home hero | "Extreme heat kills more people than any other weather hazard, and the people who cannot move indoors — construction crews, couriers, event staff — absorb the worst of it. City officers and employers both face the same two failures: heatmaps that don't explain themselves, and AI that answers weather questions it can't actually verify. This is HeatSafe 2030 — Detect. Explain. Protect." |
| 2 | 0:15–0:35 | Map + layer switching + hotspot click | "The Urban Heat Command Center covers a real five-by-five-kilometre analysis area in Hangzhou with four hundred production grids, built from Landsat 9 thermal imagery, Sentinel-2 land cover, and WorldPop demographics — public data, fully traceable. Nine layers switch live; I'm selecting the top-risk hotspot." |
| 3 | 0:35–0:55 | Selected panel + actions | "The diagnosis decomposes risk into hazard, exposure, vulnerability, and adaptive-capacity gap — each with its weighted contribution. Priority actions come with their evidence and public guidance sources, WHO and UN-Habitat. The QA contract version is on screen; every number the UI shows must exist in a validated data contract." |
| 4 | 0:55–1:25 | **Heat Action Planner** (2025 → afternoon; then 2023 early) | "The module I built for this hackathon: the Heat Action Planner. Choose a scenario — construction, delivery, events, training. Choose a summer and a work window. It reads frozen station observations from a peer-auditable research artifact: this 2025 afternoon window averaged thirty-three-point-one degrees, with a hundred and eighty-two hours above thirty-five. All four windows rank side by side; the early-morning alternative is four-point-four degrees cooler on means, confirmed on day-paired contrasts. And the boundaries are explicit: no WBGT, no forecast, site-specific — when data is missing it refuses to assess instead of inventing." |
| 5 | 1:25–1:50 | Agent drawer with evidence cards + fail-closed | "The copilot shares the same contract. It answers with structured evidence cards and can drive the map — and when I ask something it cannot ground, it fails closed and says so. That's the design thesis: an AI decision assistant earns trust by refusing to fabricate." |
| 6 | 1:50–2:20 | Research Studio + 2024 failure | "Underneath is real science: four years of hourly station-versus-reanalysis data. A 2023-trained calibration cut held-out summer error thirty-five-point-four percent in 2025 and thirty-five-point-seven in 2026, with bootstrap confidence intervals — and 2024, where the same model transferred negatively, is published as a first-class failure case, not a footnote. Negative results stay visible." |
| 7 | 2:20–2:40 | Architecture beat: static diagram overlay | "Architecturally: a React and maplibre frontend, a Pages function routing to a frozen Cloudflare Worker for the grounded agent, and a Python research pipeline that freezes contract-checked artifacts — the UI cannot display a number the contract doesn't contain." |
| 8 | 2:40–3:00 | Hero + end card | "HeatSafe 2030 turns measured heat into explained risk and defensible work-window decisions — with AI that shows its evidence and admits its limits. Detect. Explain. Protect." |

## Recording notes

- Same capture setup as 120s version. Shot 7 overlays `ARCHITECTURE.svg` at 40% opacity over the live map.
- Numbers appear on screen as they are spoken; if any live value differs from the script, re-record with the live value (numbers follow the product, never the reverse).
