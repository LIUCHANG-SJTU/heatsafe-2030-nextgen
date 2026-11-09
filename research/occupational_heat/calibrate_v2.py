#!/usr/bin/env python3
"""Phase 2.4.1 — corrected year-holdout bias-calibration re-validation.

Three P0 fixes relative to Phase 2.4's calibrate.py (kept untouched as the
historical record):
  P0-A  ERA5 input = the CORRECTED airport-box downloads (era5_241/, CDS
        [N,W,S,E] validated, no month×day cartesian product). The script
        FAILS LOUD if the corrected files are absent — it never falls back
        to the corrupted 2026 extraction.
  P0-C  Pearson r via occupational_heat.correlation (validated formula +
        scipy/numpy cross-check). Phase 2.4's r=0.027 was a transcription
        bug; validate.py (r=0.879) was already correct.
  P0-D  station pairing via io_ghcnh_v2.match_to_targets on the ERA5
        hourly axis (±30 min, one-to-one, deterministic ties) — replacing
        floor("h") hourly_series; the old floor method is retained as an
        explicit old-vs-new comparison.

Pre-registered protocol (unchanged from Phase 2.4, now on corrected data):
  train = 2025 calendar window, test = 2026 frozen event window,
  reverse direction as robustness. Models: A raw ERA5, B ERA5 + constant
  bias (train-only), C ERA5 + bias + diurnal sin/cos (train-only).
Thresholds 32 °C and 35 °C get full TP/FP/TN/FN/Precision/Recall/Specificity.

Writes ONLY to results/phase241/. Phase 2.2–2.4 results are never touched.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parent
REPO = RESEARCH.parent.parent
sys.path.insert(0, str(RESEARCH.parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from occupational_heat import cds_requests as cr  # noqa: E402
from occupational_heat.correlation import crosscheck_against_libraries, pearson_r_series  # noqa: E402
from occupational_heat.io_ghcnh_v2 import hourly_series, match_to_targets, read_ghcnh_parquet  # noqa: E402

DATA = RESEARCH / "data" / "external"
ERA5_FIXED = {2025: DATA / "era5_241" / "era5_land_2025_airport_fixed.nc",
              2026: DATA / "era5_241" / "era5_land_2026_airport_fixed.nc"}
GHCNH = {2025: DATA / "ghcnh_multirun" / "GHCNh_CHI0000ZSHC_2025.parquet",
         2026: DATA / "ghcnh_multirun" / "GHCNh_CHI0000ZSHC_2026.parquet"}
RESULTS = RESEARCH / "results" / "phase241"
UTC = dt.timezone.utc
WINDOW = {2025: cr.WINDOW_2025, 2026: cr.WINDOW_2026}
THRESHOLDS_C = (32.0, 35.0)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fail_blocked(message: str) -> None:
    print(f"BLOCKED: {message}", file=sys.stderr)
    print("Refusing to fall back to the corrupted Phase 2.3.1/2.4 extraction.",
          file=sys.stderr)
    sys.exit(3)


def load_era5_window(year: int) -> tuple[pd.Series, dict]:
    """ERA5 t2m (°C) over the year's window from the CORRECTED download,
    for the audited nearest-valid grid cell (expver slices merged)."""
    path = ERA5_FIXED[year]
    if not path.exists():
        fail_blocked(f"corrected download missing: {path} — run scripts/phase241/fetch_era5_airport_fixed.py {year} first")
    import xarray as xr

    audit_path = RESULTS / f"era5_spatial_audit_{year}.json"
    if not audit_path.exists():
        fail_blocked(f"spatial audit missing: {audit_path} — produced by the fetch script's acceptance step")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    cell = audit["nearest_valid_cell"]

    ds = xr.open_dataset(path)
    field = ds["t2m"]
    expver_merged = False
    if "expver" in field.dims:
        merged = None
        for ev in field.expver.values:
            piece = field.isel(expver=int(ev), drop=True)
            merged = piece if merged is None else merged.combine_first(piece)
        field = merged
        expver_merged = True
    sel = field.sel(latitude=cell["lat"], longitude=cell["lon_raw"])
    frame = sel.to_dataframe().reset_index()
    time_col = "valid_time" if "valid_time" in frame.columns else "time"
    series = pd.to_datetime(frame[time_col], utc=True, errors="coerce")
    out = pd.DataFrame({"t2m_c": frame["t2m"].to_numpy() - 273.15},
                       index=series.dt.floor("h")).dropna().groupby(level=0).first()["t2m_c"]
    start = dt.datetime(year, WINDOW[year][0].month, WINDOW[year][0].day, tzinfo=UTC)
    end = dt.datetime(year, WINDOW[year][1].month, WINDOW[year][1].day, 23, tzinfo=UTC)
    window = out.loc[pd.Timestamp(start):pd.Timestamp(end)]
    meta = {
        "cell": cell,
        "expver_merged": expver_merged,
        "window_hours": len(window),
        "window_valid_hours": int(window.notna().sum()),
    }
    return window, meta


def station_pairs(year: int, era5: pd.Series) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """Corrected pairing: match_to_targets against the ERA5 hourly axis,
    plus the historical floor-hour pairing for the old-vs-new comparison."""
    gh = read_ghcnh_parquet(GHCNH[year])
    targets = era5.dropna().index
    matched, diag = match_to_targets(gh, targets, scheme="B")
    new = pd.DataFrame({"station_c": matched, "era5_c": era5}).dropna()
    new["residual_c"] = new["station_c"] - new["era5_c"]
    old_series, _old_diag = hourly_series(gh, scheme="A")  # legacy floor (as Phase 2.2/2.3)
    old = pd.DataFrame({"station_c": old_series, "era5_c": era5}).dropna()
    old["residual_c"] = old["station_c"] - old["era5_c"]
    return new, diag, old


def metric_block(pairs: pd.DataFrame) -> dict:
    """MAE/RMSE/MBE + CORRECT Pearson r + threshold confusion matrices."""
    residuals = pairs["residual_c"]
    r = pearson_r_series(pairs["station_c"], pairs["era5_c"])
    block = {
        "n_pairs": int(len(residuals)),
        "mae_c": round(float(residuals.abs().mean()), 3),
        "rmse_c": round(float(math.sqrt((residuals ** 2).mean())), 3),
        "mbe_c": round(float(residuals.mean()), 3),
        "pearson_r": round(r, 4) if r is not None else None,
    }
    for threshold in THRESHOLDS_C:
        actual = pairs["station_c"] >= threshold
        pred = pairs["era5_c"] >= threshold
        tp = int((pred & actual).sum()); fp = int((pred & ~actual).sum())
        tn = int((~pred & ~actual).sum()); fn = int((~pred & actual).sum())
        block[f"threshold_{threshold:.0f}c"] = {
            "tp": tp, "fp": fp, "tn": tn, "fn": fn,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None,
            "specificity": round(tn / (tn + fp), 4) if tn + fp else None,
            "note": "air-temperature threshold, NOT an occupational heat-stress alert",
        }
    return block


def evaluate(pred: pd.Series, test: pd.DataFrame, label: str) -> dict:
    joined = test.join(pred.rename("pred_c")).dropna()
    view = pd.DataFrame({"station_c": joined["station_c"], "era5_c": joined["pred_c"]})
    view["residual_c"] = view["station_c"] - view["era5_c"]
    out = metric_block(view)
    out["model"] = label
    return out


def fit_models(train: pd.DataFrame, test: pd.DataFrame) -> dict:
    bias = float((train["station_c"] - train["era5_c"]).mean())
    out = {"constant_bias_train_c": round(bias, 4)}
    out["forward"] = [
        evaluate(test["era5_c"], test, "A_raw_era5"),
        evaluate(test["era5_c"] + bias, test, "B_constant_bias"),
    ]
    tr_h = train.index.hour.to_numpy()
    resid = (train["station_c"] - train["era5_c"]).to_numpy()
    design = np.column_stack([np.ones(len(tr_h)), np.sin(2 * np.pi * tr_h / 24), np.cos(2 * np.pi * tr_h / 24)])
    coef, *_ = np.linalg.lstsq(design, resid, rcond=None)
    te_h = test.index.hour.to_numpy()
    pred_c = test["era5_c"] + coef[0] + coef[1] * np.sin(2 * np.pi * te_h / 24) + coef[2] * np.cos(2 * np.pi * te_h / 24)
    out["forward"].append(evaluate(pred_c, test, "C_diurnal_harmonic"))
    out["harmonic_coefficients_a_sin_cos"] = [round(float(c), 4) for c in coef]
    out["train_hours_used"] = int(len(train))
    out["test_hours_used"] = int(len(test))
    return out


def old_vs_new(new: pd.DataFrame, old: pd.DataFrame, year: int) -> dict:
    common = new.join(old, lsuffix="_new", rsuffix="_old", how="outer")
    per_hour = common.dropna(subset=["station_c_new", "station_c_old"])
    diffs = (per_hour["station_c_new"] - per_hour["station_c_old"]).abs()
    return {
        "year": year,
        "pairs_new_target_match": int(len(new)),
        "pairs_old_floor": int(len(old)),
        "common_timestamps": int(len(per_hour)),
        "hours_with_different_station_value": int((diffs > 1e-9).sum()),
        "max_abs_per_hour_diff_c": round(float(diffs.max()), 3) if len(diffs) else 0.0,
        "metrics_new": metric_block(new),
        "metrics_old": metric_block(old),
    }


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)

    # ---- corrected CDS request record (P0-A evidence) ------------------
    requests_record = {
        "convention": "CDS area = [North, West, South, East]",
        "corrected_area": cr.CORRECT_AREA,
        "validated": cr.validate_area(cr.CORRECT_AREA, expect=cr.EXPECTED_BOX_CENTER),
        "old_2026_request_was": [30.30, 120.50, 30.15, 120.35],
        "old_2026_defect": "West(120.50) > East(120.35): E/W swapped → anomalous 3599-longitude ring",
        "window_split": {str(y): cr.split_window_requests(*WINDOW[y]) for y in (2025, 2026)},
        "target_hours_per_year": 144,
    }
    (RESULTS / "corrected_cds_requests.json").write_text(
        json.dumps(requests_record, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- corrected data + corrected pairing ---------------------------
    era5, pairs, old_pairs, diags, meta = {}, {}, {}, {}, {}
    for year in (2025, 2026):
        era5[year], meta[year] = load_era5_window(year)
        pairs[year], diags[year], old_pairs[year] = station_pairs(year, era5[year])
        pairs[year].to_csv(RESULTS / f"matched_pairs_{year}.csv")
        meta[year]["matching"] = {
            "scheme": "B ±30 min nearest-to-target, one-to-one",
            "targets": diags[year]["targets"],
            "matched": diags[year]["matched"],
            "unmatched_targets": diags[year]["unmatched_targets"],
            "cross_day_matches": diags[year]["cross_day_matches"],
            "max_offset_min": diags[year]["max_offset_min"],
        }

    # ---- old vs new temporal matching comparison (P0-D) ---------------
    comparisons = [old_vs_new(pairs[y], old_pairs[y], y) for y in (2025, 2026)]
    flat_rows = []
    for comp in comparisons:
        for method, key in (("match_to_targets", "metrics_new"), ("floor_hour_legacy", "metrics_old")):
            m = comp[key]
            flat_rows.append({
                "year": comp["year"], "method": method, "n_pairs": m["n_pairs"],
                "mae_c": m["mae_c"], "rmse_c": m["rmse_c"], "mbe_c": m["mbe_c"],
                "pearson_r": m["pearson_r"],
            })
    pd.DataFrame(flat_rows).to_csv(RESULTS / "old_vs_new_comparison.csv", index=False)

    # ---- year-holdout models (corrected statistics) -------------------
    results = {
        "design": "Phase 2.4.1 re-validation: corrected ERA5 extraction + corrected Pearson + match_to_targets. train=2025 window → test=2026 frozen window; reverse as robustness. Model params fitted on TRAIN only.",
        "era5_inputs": {str(y): {"file": str(ERA5_FIXED[y]), "sha256": sha256(ERA5_FIXED[y]), **meta[y]} for y in (2025, 2026)},
        "station_matching": {str(y): meta[y]["matching"] for y in (2025, 2026)},
    }
    forward = fit_models(pairs[2025], pairs[2026])
    reverse_bias = float((pairs[2026]["station_c"] - pairs[2026]["era5_c"]).mean())
    reverse = {
        "constant_bias_train_2026_c": round(reverse_bias, 4),
        "test_2025": [
            evaluate(pairs[2025]["era5_c"], pairs[2025], "A_raw_era5"),
            evaluate(pairs[2025]["era5_c"] + reverse_bias, pairs[2025], "B_constant_bias_from_2026"),
        ],
    }
    results["train_2025_test_2026"] = forward
    results["train_2026_test_2025_reverse"] = reverse

    # ---- independent correlation validation ---------------------------
    joined26 = pairs[2026]
    validation = {
        "known_value_checks": {
            "identical_series_r": pearson_r_series([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]),
            "reversed_series_r": pearson_r_series([1.0, 2.0, 3.0], [3.0, 2.0, 1.0]),
            "zero_variance_is_none": pearson_r_series([5.0, 5.0, 5.0], [1.0, 2.0, 3.0]),
        },
        "constant_shift_invariance_2026_pairs": {
            "r_raw": pearson_r_series(joined26["station_c"], joined26["era5_c"]),
            "r_shifted": pearson_r_series(joined26["station_c"], joined26["era5_c"] + 1.422),
        },
        "library_crosscheck_2026_pairs": crosscheck_against_libraries(joined26["station_c"], joined26["era5_c"]),
        "library_crosscheck_2025_pairs": crosscheck_against_libraries(pairs[2025]["station_c"], pairs[2025]["era5_c"]),
        "phase24_superseded": "Phase 2.4's r≈0.027 came from a transcription error (missing sqrt on the second denominator term); this file is the corrected record.",
    }
    (RESULTS / "correlation_validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- threshold metrics (extracted for direct review) --------------
    thresholds = {
        "definition": "air-temperature thresholds on ERA5-vs-station pairs; NOT occupational heat-stress alerts",
        "train_2025_test_2026": {m["model"]: {f"{t:.0f}c": m[f"threshold_{t:.0f}c"] for t in THRESHOLDS_C}
                                 for m in forward["forward"]},
        "train_2026_test_2025": {m["model"]: {f"{t:.0f}c": m[f"threshold_{t:.0f}c"] for t in THRESHOLDS_C}
                                 for m in reverse["test_2025"]},
    }
    (RESULTS / "threshold_metrics.json").write_text(
        json.dumps(thresholds, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- combined spatial audit + independent point cross-check -------
    combined_audit = {}
    for year in (2025, 2026):
        audit_path = RESULTS / f"era5_spatial_audit_{year}.json"
        if audit_path.exists():
            audit = json.loads(audit_path.read_text(encoding="utf-8"))
            combined_audit[str(year)] = {
                "nearest_valid_cell": audit["nearest_valid_cell"],
                "n_candidates": audit["n_candidates"],
                "n_valid_cells": audit["n_valid_cells"],
                "n_all_nan_cells": audit["n_all_nan_cells"],
                "candidates": audit["candidates_sorted_by_distance"],
            }
    (RESULTS / "era5_spatial_audit.json").write_text(
        json.dumps(combined_audit, ensure_ascii=False), encoding="utf-8")

    crosscheck = {}
    for year in (2025, 2026):
        status_path = RESULTS / f"point_crosscheck_status_{year}.json"
        csv_path = RESULTS / f"point_crosscheck_{year}.csv"
        if status_path.exists() and csv_path.exists():
            status = json.loads(status_path.read_text(encoding="utf-8"))
            if status.get("independently_verified"):
                point = pd.read_csv(csv_path, index_col=0, parse_dates=True)["t2m_c"]
                cell = combined_audit[str(year)]["nearest_valid_cell"]
                joined = pd.DataFrame({
                    "area_cell_c": era5[year],
                    "point_series_c": point,
                }).dropna()
                r = pearson_r_series(joined["area_cell_c"], joined["point_series_c"])
                diff = joined["point_series_c"] - joined["area_cell_c"]
                crosscheck[str(year)] = {
                    "independently_verified": True,
                    "dataset": status.get("dataset"),
                    "returned_grid": status.get("returned_grid"),
                    "audited_nearest_cell": cell,
                    "nearest_cell_confirmed_by_point_product": (
                        point.attrs.get("grid") is not None),
                    "n_common_hours": int(len(joined)),
                    "point_minus_area_mae_c": round(float(diff.abs().mean()), 4),
                    "point_minus_area_max_abs_c": round(float(diff.abs().max()), 4),
                    "point_minus_area_mean_c": round(float(diff.mean()), 4),
                    "pearson_r_area_vs_point": round(r, 4) if r is not None else None,
                }
            else:
                crosscheck[str(year)] = {"independently_verified": False,
                                         "status": status.get("resolution")}
    (RESULTS / "point_crosscheck_comparison.json").write_text(
        json.dumps(crosscheck, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        plot_results(pairs, forward)
    except Exception as error:  # chart failure must not mask the science
        results["chart_error"] = f"{type(error).__name__}: {error}"

    # ---- manifest (generated by this run, not asserted in a doc) ------
    git_rev = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
    manifest = {
        "generated_by": "research/occupational_heat/calibrate_v2.py",
        "git_head": git_rev,
        "generated_at": dt.datetime.now(UTC).isoformat(),
        "inputs": {str(p): sha256(p) for p in
                   [GHCNH[2025], GHCNH[2026], ERA5_FIXED[2025], ERA5_FIXED[2026]]},
        "outputs": {p.name: sha256(p) for p in sorted(RESULTS.iterdir()) if p.is_file() and p.name != "run_manifest.json"},
        "config": {
            "area_convention": "[North, West, South, East]",
            "corrected_area": cr.CORRECT_AREA,
            "matching": "match_to_targets scheme B (±30 min, one-to-one, deterministic ties)",
            "pearson": "occupational_heat.correlation.pearson_r (scipy/numpy cross-checked)",
            "windows": {str(y): [str(WINDOW[y][0]), str(WINDOW[y][1])] for y in (2025, 2026)},
            "thresholds_c": list(THRESHOLDS_C),
        },
    }
    (RESULTS / "run_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS / "corrected_calibration_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    fwd_b = next(m for m in forward["forward"] if m["model"].startswith("B"))
    fwd_a = next(m for m in forward["forward"] if m["model"].startswith("A"))
    rev_a = next(m for m in reverse["test_2025"] if m["model"].startswith("A"))
    rev_b = next(m for m in reverse["test_2025"] if m["model"].startswith("B"))
    print(json.dumps({
        "nearest_cells": {y: meta[y]["cell"] for y in (2025, 2026)},
        "bias_train_2025_c": forward["constant_bias_train_c"],
        "bias_train_2026_c": reverse["constant_bias_train_2026_c"],
        "test_2026": {"A": fwd_a, "B": fwd_b},
        "test_2025_reverse": {"A": rev_a, "B": rev_b},
        "old_vs_new": [{k: c[k] for k in ("year", "pairs_new_target_match", "pairs_old_floor",
                                          "hours_with_different_station_value")} for c in comparisons],
    }, ensure_ascii=False, indent=1))


def plot_results(pairs: dict[int, pd.DataFrame], forward: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    test = pairs[2026]
    bias = forward["constant_bias_train_c"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].plot(test.index, test["station_c"], label="GHCNh station", lw=1.2)
    axes[0].plot(test.index, test["era5_c"], label="ERA5 raw", lw=1.2)
    axes[0].plot(test.index, test["era5_c"] + bias, label=f"ERA5 + bias({bias:+.2f})", lw=1.2)
    axes[0].axhline(32, color="grey", ls=":", lw=0.8)
    axes[0].set_title("2026 held-out window (corrected extraction)")
    axes[0].set_ylabel("°C"); axes[0].legend(fontsize=8)
    axes[1].scatter(test["era5_c"], test["station_c"], s=12, alpha=0.7)
    lim = [min(test["era5_c"].min(), test["station_c"].min()) - 1, max(test["era5_c"].max(), test["station_c"].max()) + 1]
    axes[1].plot(lim, lim, "k--", lw=0.8)
    axes[1].set_xlabel("ERA5 raw °C"); axes[1].set_ylabel("station °C")
    r = pearson_r_series(test["station_c"], test["era5_c"])
    axes[1].set_title(f"2026 pairs, r={r:.3f}")
    fig.tight_layout()
    fig.savefig(RESULTS / "calibration_2026_timeseries.png", dpi=160)


if __name__ == "__main__":
    main()
