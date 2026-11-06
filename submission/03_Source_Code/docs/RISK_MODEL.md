# Preliminary Risk Model

## Status and interpretation

The M0 score is a **preliminary transparent heuristic** for engineering validation. It is not a validated epidemiological model, a causal model, or an official risk classification. A value such as 87 means that a grid ranks highly under the documented inputs and assumptions; it does not mean an 87% probability of harm.

All component scores are bounded to `[0, 1]`. Continuous regional variables use 5th-to-95th-percentile robust scaling with clipping. Constant inputs receive a neutral score of 0.5. Required missing values fail closed instead of being silently imputed.

## Equation

```text
R = 100 * (0.40 H + 0.25 E + 0.20 V + 0.15 (1 - A))
```

The weights are project assumptions:

| Component | Weight | M0 calculation |
|---|---:|---|
| Hazard `H` | 0.40 | 45% Landsat-style LST spatial score, 35% historical temperature percentile, 20% heat exceedance duration |
| Exposure `E` | 0.25 | Robust normalized `log1p(total population)` |
| Vulnerability `V` | 0.20 | Robust normalized `0.7 * 65+ share + 0.3 * 0-14 share` |
| Adaptive capacity `A` | 0.15 | Robust normalized NDVI proxy |

The age calculation is intentionally limited. No disability, income, health, or household variable may be added without a lawful public source and a defensible interpretation.

## Temperature scenario

M0 accepts `temperature_delta` from 0 to 5 degrees Celsius. It is a sensitivity control:

- the regional Landsat-style spatial contrast stays relative;
- historical anomaly percentile increases by `0.08 * delta`, capped at 1;
- exceedance duration increases by `2 * delta` fixture hours;
- reported fixture LST increases by the selected delta.

These response functions are provisional UI/pipeline assumptions, not physical or causal forecasts. Every scenario response states this limitation.

## Sensitivity analysis interface

`RiskWeights` is immutable and validates non-negative weights summing to 1. Future work should run at least three documented sets and compare:

- overlap among top-risk deciles;
- rank correlation;
- hotspot stability;
- population classified above the chosen action threshold.

The current `70` high-risk threshold is also a project assumption and must be calibrated or replaced before real-world use.

## M1 component modes

When `population_mode=real` is explicitly selected:

| Component | Mode | M1 source |
|---|---|---|
| Hazard | FIXTURE | M0 synthetic thermal/climate inputs |
| Exposure | REAL | WorldPop API 2026 estimated total population |
| Vulnerability | REAL | WorldPop API 2026 estimated age 0-14 and 65+ population |
| Adaptive capacity | FIXTURE | M0 synthetic NDVI input |
| Complete risk score | MIXED | Deterministic combination of the components above |

The API never silently selects REAL population. If the complete 100-grid artifact is unavailable, `population_mode=real` fails. Normalization metadata and its 5th/95th percentile bounds are returned with each analysis.

## M2 component modes

When `population_mode=real` and `temperature_mode=real` are explicitly selected:

| Component | Mode | M2 source |
|---|---|---|
| Surface temperature | REAL | One QA-screened Landsat C2 L2 ST scene, median aggregated to 250 m |
| Hazard | MIXED | REAL spatial LST plus fixture/not-yet-available ERA5 temporal inputs |
| Exposure | REAL | M1 WorldPop estimated population |
| Vulnerability | REAL | M1 WorldPop estimated age groups |
| Adaptive capacity | FIXTURE | Sentinel-2 NDVI is not connected until M3 |
| Complete risk score | MIXED | Deterministic combination of mixed components |

The single-scene LST is a spatial snapshot, not a complete heat hazard or air
temperature product. `temperature_mode=real` requires the canonical M1 REAL
population artifact so both sources share the exact projected `pilot_v1` grid.

## M3A component modes

When `population_mode=real`, `temperature_mode=real`, and
`vegetation_mode=real` are explicitly selected:

| Component | Mode | M3A source |
|---|---|---|
| Spatial surface temperature | REAL | M2 QA-screened Landsat LST |
| Hazard | MIXED | REAL spatial LST plus fixture/not-yet-available temporal context |
| Exposure | REAL | M1 WorldPop estimated population |
| Vulnerability | REAL | M1 WorldPop estimated age groups |
| Vegetation observation | REAL | QA-screened Sentinel-2 L2A NDVI |
| Adaptive capacity | REAL source, heuristic method | Percentile rank of `green_fraction_grid` |
| Complete risk score | MIXED | Deterministic combination of the components above |

`green_fraction_grid` uses clear observed pixels as its denominator, so clear
water remains non-green. `green_fraction_land` excludes water and is retained as
a diagnostic. The formal green threshold `NDVI > 0.30` and percentile mapping
are project heuristics. API responses therefore report
`model_status=PRELIMINARY_HEURISTIC` independently of `data_mode`.

## M3B spatiotemporal hazard

Landsat median LST is converted to deterministic average percentile ranks
`L_i`. The shared ERA5 temporal severity is `S`:

```text
S = 0.7 * historical_temperature_percentile
    + 0.3 * min(consecutive_hot_hours_at_reference / 24, 1)
H_i = 0.7 * L_i + 0.3 * S
```

The final risk equation and `40/25/20/15` weights are unchanged. With all
inputs REAL, `data_mode=REAL`; the methods remain explicitly heuristic.
Because `S` is shared, 60/40 through 80/20 Landsat/ERA5 weights change hazard
levels but not spatial ordering. This rank invariance is mathematical, not
independent evidence of model stability.

## M3B.1 vulnerability method audit

The primary method is `AGE_COMPOSITION_VULNERABILITY_HEURISTIC`:

```text
elderly_share = population_65_plus / population_total
child_share = population_0_14 / population_total
V_raw = 0.7 * elderly_share + 0.3 * child_share
V = robust_normalize(V_raw)
```

Zero-population grids receive zero shares and `NO_POPULATION` composition
status. The former count method is retained as
`AGE_COUNT_VULNERABILITY_LEGACY` in the M3B.1 audit, but is no longer the
primary risk input. This separates population magnitude in Exposure from age
composition in Vulnerability. Derived artifacts and API responses use the same
component-source gate; `REAL` is never assigned as an unconditional analysis
literal.
