#!/usr/bin/env python3
"""Phase 2.3.1 — recomputed 2026 validation with correct target-axis matching,
spatial collocation audit, and same-local-date paired work windows.

Writes ONLY to research/occupational_heat/results/phase231/ (versioned;
Phase 2.2/2.3 results untouched).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parent
sys.path.insert(0, str(RESEARCH.parent))

import pandas as pd  # noqa: E402

from occupational_heat import provenance  # noqa: E402
from occupational_heat.io_era5 import read_era5_parquet  # noqa: E402
from occupational_heat.io_ghcnh_v2 import hourly_series, match_to_targets, read_ghcnh_parquet  # noqa: E402
from occupational_heat.validate import metrics, pair_hourly  # noqa: E402
from occupational_heat.work_windows import pairwise_contrast, window_exposure  # noqa: E402

GH_FILE = RESEARCH / "data" / "external" / "ghcnh_2026" / "GHCNh_CHI0000ZSHC_2026.parquet"
ERA5_FILE = Path("/home/liuchang/Projects/heatsafe-2030/data/processed/era5/era5_event_2026.parquet")
ERA5_META = Path("/home/liuchang/Projects/heatsafe-2030/data/provenance/era5/event.metadata.json")
RESULTS = RESEARCH / "results" / "phase231"
WINDOW_START, WINDOW_END = "2026-07-27T00:00Z", "2026-08-01T23:00Z"
STATION = {"lat": 30.2283, "lon": 120.4317, "name": "XIAOSHAN (GHCNh CHI0000ZSHC)"}
AOI_CENTER = {"lat": 30.2556, "lon": 120.1452}  # centroid of the 20x20 lattice (Phase 2.1 audit)


def haversine_km(a: dict, b: dict) -> float:
    r = 6371.0088
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp = p2 - p1
    dl = math.radians(b["lon"] - a["lon"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(h)), 2)


def daily_ranges(series: pd.Series, tz: str = "Asia/Shanghai") -> pd.DataFrame:
    local = series.tz_convert(tz).dropna()
    rows = []
    for day, group in local.groupby(local.index.date):
        rows.append({"local_date": str(day), "tmin_c": round(float(group.min()), 2), "tmax_c": round(float(group.max()), 2), "diurnal_range_c": round(float(group.max() - group.min()), 2)})
    return pd.DataFrame(rows)


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    gh = read_ghcnh_parquet(GH_FILE)
    era5_full = read_era5_parquet(ERA5_FILE)["air_temperature_c"]
    era5_window = era5_full.loc[WINDOW_START:WINDOW_END]
    targets = era5_window.index

    # ---- P0-B: spatial collocation audit from REAL provenance metadata ----
    meta = json.loads(ERA5_META.read_text(encoding="utf-8"))
    frozen_grid = {"lat": float(meta["returned_latitude"]), "lon": float(meta["returned_longitude"]), "requested": [float(meta["requested_latitude"]), float(meta["requested_longitude"])], "selection": meta.get("spatial_selection_method")}
    spatial = {
        "frozen_era5_grid_point": frozen_grid,
        "station": STATION,
        "distance_station_to_frozen_grid_km": haversine_km(STATION, frozen_grid),
        "distance_station_to_aoi_center_km": haversine_km(STATION, AOI_CENTER),
        "frozen_grid_to_aoi_center_km": haversine_km(frozen_grid, AOI_CENTER),
        "representativeness_note": "ERA5-Land ~9 km grid point vs point observation; distances computed by haversine on WGS84",
    }

    # ---- P0-A: legacy floor (Scheme A baseline) + correct target matching ----
    schemes_out: dict = {}
    legacy_series, legacy_diag = hourly_series(gh, scheme="A")
    legacy_window = legacy_series.loc[WINDOW_START:WINDOW_END]
    legacy_pair = pair_hourly(legacy_window, era5_window)
    schemes_out["A_legacy_floor"] = {"metrics": metrics(legacy_pair.pairs, legacy_pair.n_eff), "n_pairs": legacy_pair.n_pairs, "note": "Phase 2.3 baseline reproduction (floor-hour)"}
    for scheme in ("B", "C"):
        series, diag = match_to_targets(gh, targets, scheme=scheme)
        pair = pair_hourly(series, era5_window)
        schemes_out[f"{scheme}_nearest_target"] = {"metrics": metrics(pair.pairs, pair.n_eff), "n_pairs": pair.n_pairs, "diagnostics": {k: v for k, v in diag.items() if k != "trace"}}
        if scheme == "B":
            standard_series, standard_pair, diag_b, trace_b = series, pair, diag, diag["trace"]

    # window completeness of scheme B
    unmatched = diag_b["unmatched_targets_count"]

    # ---- P0-C: same-local-date paired work windows (scheme B station obs) ----
    local = standard_series.tz_convert("Asia/Shanghai")
    per_day: list[dict] = []
    required = {"early": {6, 7, 8, 9}, "standard": {8, 9, 10, 11}, "afternoon": {13, 14, 15, 16}, "late": {15, 16, 17, 18}}
    day_matrix: list[dict] = []
    for day, group in local.groupby(local.index.date):
        hours = set(group.index.hour)
        entry = {"local_date": str(day), "hours_present": len(hours)}
        for name, req in required.items():
            entry[f"{name}_complete"] = req.issubset(hours)
            sub = group[group.index.hour.isin(req)]
            entry[f"{name}_mean_c"] = round(float(sub.mean()), 2) if len(sub) == len(req) else None
        day_matrix.append(entry)
    common_days = [row for row in day_matrix if all(row[f"{name}_complete"] for name in required)]
    for row in common_days:
        row["early_minus_standard_c"] = round(row["early_mean_c"] - row["standard_mean_c"], 2)
        row["afternoon_minus_standard_c"] = round(row["afternoon_mean_c"] - row["standard_mean_c"], 2)
    if common_days:
        diffs_e = [row["early_minus_standard_c"] for row in common_days]
        diffs_a = [row["afternoon_minus_standard_c"] for row in common_days]
        paired_contrast = {
            "n_complete_days": len(common_days),
            "early_minus_standard_mean_c": round(sum(diffs_e) / len(diffs_e), 2),
            "early_minus_standard_median_c": sorted(diffs_e)[len(diffs_e) // 2],
            "early_minus_standard_range": [min(diffs_e), max(diffs_e)],
            "afternoon_minus_standard_mean_c": round(sum(diffs_a) / len(diffs_a), 2),
            "afternoon_minus_standard_median_c": sorted(diffs_a)[len(diffs_a) // 2],
            "afternoon_minus_standard_range": [min(diffs_a), max(diffs_a)],
            "direction_consistent_across_days": all(d < 0 for d in diffs_e) and all(d > 0 for d in diffs_a),
        }
    else:
        paired_contrast = {"n_complete_days": 0}

    # whole-window (uncorrected Phase 2.3 style) for comparison
    windows_table = window_exposure(standard_series)
    windows_table.to_csv(RESULTS / "work_windows_2026_schemeB.csv", index=False)
    pd.DataFrame(day_matrix).to_csv(RESULTS / "paired_work_windows_by_day.csv", index=False)

    # ---- Task D: honest daily-range statistics (station vs ERA5) ----
    st_ranges = daily_ranges(standard_series)
    e5_ranges = daily_ranges(era5_window)
    daily_ranges_df = st_ranges.merge(e5_ranges, on="local_date", suffixes=("_station", "_era5"))
    daily_ranges_df["range_diff_c"] = (daily_ranges_df["diurnal_range_c_station"] - daily_ranges_df["diurnal_range_c_era5"]).round(2)
    daily_ranges_df.to_csv(RESULTS / "day_range_statistics.csv", index=False)
    window_extents = {
        "station_window_extent_c": round(float(standard_series.max() - standard_series.min()), 2),
        "era5_window_extent_c": round(float(era5_window.max() - era5_window.min()), 2),
        "definition_note": "these are WHOLE-WINDOW max-min extents (Phase 2.3's '14.0/10.4'), NOT diurnal ranges; per-local-day diurnal ranges are in day_range_statistics.csv",
    }

    trace_path = RESULTS / "temporal_matching_v2.csv"
    RESULTS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(trace_b).to_csv(trace_path, index=False)

    report = {
        "study": "Phase 2.3.1 recomputed 2026 validation (correct target-axis matching + spatial audit + same-date paired windows)",
        "spatial_collocation": spatial,
        "schemes": schemes_out,
        "scheme_b_completeness": {"targets": len(targets), "unmatched": unmatched},
        "paired_window_contrast": paired_contrast,
        "window_extent_correction": window_extents,
        "scope": provenance.SCOPE_MARKERS,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "validation_2026_recomputed.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS / "spatial_collocation_audit.json").write_text(json.dumps(spatial, ensure_ascii=False, indent=2), encoding="utf-8")
    provenance.write_manifest(RESULTS, {"inputs": {
        "ghcnh_2026_parquet_sha256": provenance.sha256(GH_FILE),
        "era5_frozen_parquet_sha256": provenance.sha256(ERA5_FILE),
        "era5_event_metadata_sha256": provenance.sha256(ERA5_META),
    }, "config": {"matching": "nearest-to-target, one-to-one, ties by (offset,time,FM15)", "schemes": ["A_legacy", "B_±30min", "C_±10min"], "window_utc": [WINDOW_START, WINDOW_END], "local_tz": "Asia/Shanghai"}})
    for name, payload in schemes_out.items():
        m = payload["metrics"]
        print(f"{name}: n={payload['n_pairs']} MAE={m.get('mae_c')} RMSE={m.get('rmse_c')} MBE={m.get('mean_bias_error_c')} r={m.get('pearson_r')}")
    print("spatial:", json.dumps(spatial, ensure_ascii=False))
    print("paired windows:", json.dumps(paired_contrast, ensure_ascii=False))
    print("window extents:", json.dumps(window_extents, ensure_ascii=False))


if __name__ == "__main__":
    main()
