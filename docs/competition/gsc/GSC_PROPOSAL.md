# HeatSafe 2030 — GSC Project Proposal

**Global Sustainability Challenge 2026–27**
**Challenge Track:** Adaptation & Resilience
**Focus Area:** Heat Resilience
**Version basis:** competition-candidate-2026-11-11 (fcf8240) + errata 3602417
**All claims traceable to:** `docs/competition/CLAIM_EVIDENCE_MATRIX.md`

---

## The Problem

Extreme urban heat is a growing challenge for communities, infrastructure, and local
governments. Cities need to answer three operational questions during heat seasons:
*which neighborhoods are most at risk, why, and what should be done first?*

In practice, these questions are hard to answer well. Satellite imagery and climate
datasets can flag potentially vulnerable areas, but translating raw observations into
fine-grained, decision-ready risk information usually produces static reports: coarse
in resolution, delivered once, and impossible to audit — a planner cannot click into a
score to see which data it came from. Meanwhile, AI-based tools that would generate
recommendations introduce a different failure mode: language models can produce fluent
answers whose numbers cannot be traced to any real dataset. For public-sector decisions
that affect vulnerable populations, untraceable evidence is as bad as no evidence.

Finally, the data layer itself needs honesty: reanalysis datasets differ from what a
real sensor on the ground records, and that gap varies by year. A decision platform
that hides this uncertainty overstates what it knows.

## Our Solution

**HeatSafe 2030** is an evidence-grounded urban heat resilience platform that turns
public satellite observations, climate reanalysis, and population data into
transparent, grid-level risk diagnosis and prioritized action recommendations.

**Spatial diagnosis.** The platform integrates four public datasets — Landsat 9 land
surface temperature, Sentinel-2 imagery, WorldPop 2026 population, and ERA5-Land
climate reanalysis — into a transparent four-dimensional framework: *heat hazard,
population exposure, social vulnerability, and adaptive capacity*. In a Hangzhou
demonstration area, it produces a 400-cell analysis at 250 m resolution: 315 eligible
land cells are ranked for heat-resilience planning; 85 water cells are excluded by a
published rule. Weights are public, and every cell's score decomposition, raw
indicators, and data-quality flags can be inspected down to the source.

**Evidence-constrained decision support.** A deterministic agent with nine
constrained read-only tools connects the spatial analysis to prioritized action
recommendations — each recommendation carries evidence citations and an explicit
scope statement. When evidence is missing, the system refuses to answer instead of
generating plausible-sounding content. This is the core design difference from
general LLM usage: no untraceable numbers enter the decision layer.

**Independent research module.** Because a decision platform is only as good as its
data, we built a separate research studio that validates the climate data layer
itself: four summer seasons (2023–2026) of hourly ground-station observations from a
NOAA GHCNh station, paired hour-by-hour against ERA5-Land reanalysis — 8,813 matched
hours. The studio presents successful validation and failure cases at the same level,
and every displayed number traces back through research results to the frozen data
files and their SHA-256 hashes.

## Prototype and Validation

We have a fully working interactive prototype covering the 400-cell Hangzhou
demonstration area, including an **offline demonstration package** that runs without
a backend or internet connection — validated with automated browser testing
(19 pass / 0 fail / 2 informational) on the production build.

The research module's key finding, from a simple bias-calibration approach trained
only on 2023 data: mean absolute error **reduced by 35.4% in retrospective 2025
evaluation and 35.7% in 2026**, with bootstrap confidence intervals excluding zero
at 1-, 3-, and 7-day block lengths. **These findings apply to the evaluated station
and its 4.38 km grid point; they have not been established as citywide performance.**

Equally important, the system discloses its own limits: 2024 showed negligible
overall improvement (+0.005 °C, below any practical threshold) and a month in which
calibration *worsened* error by 0.49 °C. The evaluation is retrospective and
time-separated, not a prospective blind test — and the platform says so on the page.
A research-data integrity audit verifies 19 source files against immutable git
baselines (16 verified, 1 known mismatch disclosed, 2 hash-recorded-only).

## Intended Impact

HeatSafe helps city planners and local decision-makers identify priority areas,
examine the evidence behind every risk estimate, and develop accountable heat
resilience strategies — moving urban climate analysis from static display toward
evidence-driven action support.

**Next steps (with this challenge's support):** engage potential users in local
government to evaluate decision-making usefulness; establish a practical pathway for
local station validation in new cities — the four-year method is templated, so a new
city means swapping the ground station and re-running the same pipeline to produce
its own bias envelope; and extend coverage beyond the demonstration area.

**SDGs:** SDG 11 (Sustainable Cities and Communities), SDG 13 (Climate Action).

## What we will NOT claim

No citywide deployment or government adoption yet; no health-outcome or policy-impact
results; no real-time forecasting; the calibration is not established for citywide
use; WBGT / heat-stress indices are not computed. All boundaries above are also
disclosed inside the product itself.
