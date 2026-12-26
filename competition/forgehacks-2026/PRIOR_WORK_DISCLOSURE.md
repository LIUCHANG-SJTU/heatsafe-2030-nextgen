# PRIOR_WORK_DISCLOSURE — honest history of HeatSafe 2030

> ForgeHacks rules: "Your project must be mainly built during the hackathon. If you build on something that already exists, clearly explain what you added during the event." This document is the "clearly explain" part. We did not participate in ForgeHacks Online 2026 (October), so the re-submission clause does not apply.

## What existed before Dec 20, 2026 (prior work)

HeatSafe 2030 began at a **United Nations data marathon** (UN-Habitat-affiliated event), where it won the **Best Visualization award**. After that event the project was developed privately and continuously:

1. **Geospatial risk pipeline (pre-hackathon):** Landsat 9 / Sentinel-2 / WorldPop 2026 / ERA5-Land ingestion over a 5 km × 5 km Hangzhou (Xiaoshan) analysis area → 400 production grids at 250 m → canonical QA contract `M4C1_CANONICAL_QA_V1`; deterministic weighted risk model (0.40/0.25/0.20/0.15).
2. **Research validation study (pre-hackathon, 2023–2026 data):** GHCNh Xiaoshan × ERA5-Land hourly calibration study; constant-bias and harmonic models; bootstrap uncertainty; the 2024 negative-transfer failure analysis. Results frozen in `research_dashboard_v1.1` with SHA-pinned sources.
3. **Research Validation Studio (pre-hackathon):** the in-product science view (four-year comparison, failure case, time series, uncertainty, evidence & QC).
4. **Grounded AI agent + Cloudflare deployment (pre-hackathon):** evidence-card agent over a frozen Cloudflare Worker with fail-closed validation; production site `heatsafe-2030.pages.dev`.
5. **Offline competition demo package (pre-hackathon):** fixture-driven offline mode with honest unavailability states.

All of the above remains fully auditable in git history (freeze tag `competition-candidate-2026-11-11` = `fcf8240`, plus the full commit chain).

## What was added DURING the hackathon window (Dec 20–27, 2026)

Everything tagged **V4.0 · Climate Intelligence Edition** on branch `competition/forgehacks-2026-heatsafe-v4` — full commit-level evidence in `COMPETITION_DELTA.md`:

- **Heat Action Planner** — new product module (end to end): frozen-data planning logic, scenario/window UI, honest unavailable states, agent hand-off, unit + component + browser tests.
- **Urban Heat Command Center** — new hero with planner/agent/evidence entry points; planner navigation.
- **Dark climate-tech design system** — whole-product visual overhaul, dark basemap palette, cyan interaction accents.
- **English-default interface** — competition edition defaults to English; Chinese remains fully supported.
- **Visible fail-closed agent fallback** — offline/error states now render in the conversation.
- **Test & E2E evidence, submission package** — 69 unit/component tests, 23-check Chromium E2E, this documentation suite.

## Why we disclose this

The competition judges explicitly score "how much was actually shipped during the hackathon." Inflating the delta would be both a rule violation and a contradiction of this product's own thesis: heat decisions deserve evidence. The honest split: **the scientific core and platform predate the event; the product's competition-facing decision layer (planner + command center + visual system + English UI) was built inside the window** and is demoable end-to-end in under two minutes.
