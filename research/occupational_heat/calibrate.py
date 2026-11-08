#!/usr/bin/env python3
"""Phase 2.4 — year-holdout bias-calibration feasibility experiment.

Same-source data: GHCNh CHI0000ZSHC (official product, 2023-2026) paired
hour-to-hour against ERA5-Land airport-box grid point (30.2N/120.5E, 7.28 km
from the station; 2025+2026 windows downloaded from CDS).

PRE-REGISTERED design (before running):
  Test window: 2026-07-27/2026-08-01 (the frozen HeatSafe event window).
  Train window: 2025-07-27/2025-08-01 (one year earlier, same calendar days).
  Model A: raw ERA5 (baseline).
  Model B: ERA5 + constant bias fitted on TRAIN only.
  Model C: ERA5 + bias + diurnal sin/cos terms fitted on TRAIN only.
  Reverse direction (2026 train -> 2025 test) is also run as a robustness
  check. No random shuffling; no test-set peeking; metrics reported per model
  on the held-out window only.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parent
sys.path.insert(0, str(RESEARCH.parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from occupational_heat.io_era5 import read_era5_netcdf  # noqa: E402
from occupational_heat.io_ghcnh_v2 import hourly_series, read_ghcnh_parquet  # noqa: E402
from occupational_heat.validate import metrics, pair_hourly  # noqa: E402

DATA = RESEARCH / "data" / "external"
RESULTS = RESEARCH / "results" / "phase24"
WIN = ("07-27", "08-01")


def window_pairs(year: int, era5_df: pd.DataFrame | None) -> pd.DataFrame | None:
    gh = read_ghcnh_parquet(DATA / "ghcnh_multirun" / f"GHCNh_CHI0000ZSHC_{year}.parquet")
    series, _ = hourly_series(gh, scheme="B")  # same standard scheme as 2.3.1
    start = pd.Timestamp(f"{year}-{WIN[0]}T00:00Z")
    end = pd.Timestamp(f"{year}-{WIN[1]}T23:00Z")
    station = series.loc[start:end]
    if era5_df is None:
        return None
    era5 = era5_df["t2m_c"].loc[start:end]
    pair = pair_hourly(station, era5)
    return pair.pairs.rename(columns={"station_c": "station", "era5_c": "era5"})


def evaluate(test_pairs: pd.DataFrame, pred: pd.Series, label: str) -> dict:
    joined = test_pairs.join(pred.rename("pred")).dropna()
    residuals = joined["station"] - joined["pred"]
    n = len(residuals)
    out = {
        "model": label,
        "n_pairs": n,
        "mae_c": round(float(residuals.abs().mean()), 3),
        "rmse_c": round(float(math.sqrt((residuals ** 2).mean())), 3),
        "mbe_c": round(float(residuals.mean()), 3),
        "hot32_detected": int((joined["pred"] >= 32).sum()),
        "hot32_actual": int((joined["station"] >= 32).sum()),
        "hot32_true_positive": int(((joined["pred"] >= 32) & (joined["station"] >= 32)).sum()),
        "hot32_false_positive": int(((joined["pred"] >= 32) & (joined["station"] < 32)).sum()),
        "hot32_false_negative": int(((joined["pred"] < 32) & (joined["station"] >= 32)).sum()),
    }
    if len(joined) > 2:
        cs = joined["station"] - joined["station"].mean()
        ce = joined["pred"] - joined["pred"].mean()
        denom = float(np.sqrt((cs ** 2).sum()) * (ce ** 2).sum())
        out["pearson_r"] = round(float((cs * ce).sum() / denom), 4) if denom else None
    return out


def main() -> None:
    RESULTS = RESEARCH / "results" / "phase24"
    RESULTS.mkdir(parents=True, exist_ok=True)

    era5_airport = read_era5_netcdf(DATA / "era5_2025" / "era5_land_2026_airport.nc")
    era5_2025 = read_era5_netcdf(DATA / "era5_2025" / "era5_land_2025_window.nc")

    pairs = {}
    for year in (2025, 2026):
        src = era5_airport if year == 2026 else era5_2025
        pair = window_pairs(year, src)
        if pair is not None and len(pair):
            pairs[year] = pair
        else:
            print(f"FATAL: no pairs for {year}", file=sys.stderr)
            sys.exit(2)

    train, test = pairs[2025], pairs[2026]
    constant_bias = float((train["station"] - train["era5"]).mean())

    results = {"design": "PRE-REGISTERED: train=2025 window, test=2026 window (frozen event); reverse run as robustness. Models: A raw ERA5, B constant-bias (train-only), C bias + diurnal sin/cos (train-only).",
               "constant_bias_train_2025_c": round(constant_bias, 3),
               "test_2026": []}

    # Model A
    results["test_2026"].append(evaluate(test, test["era5"], "A_raw_era5"))
    # Model B
    results["test_2026"].append(evaluate(test, test["era5"] + constant_bias, "B_constant_bias"))
    # Model C: diurnal harmonics fitted on train
    tr_hours = train.index.hour.to_numpy()
    X_train = np.column_stack([np.ones(len(tr_hours)), tr_hours * 0 + 1, np.sin(2 * np.pi * tr_hours / 24), np.cos(2 * np.pi * tr_hours / 24)])
    y_train = train["station"].to_numpy() - train["era5"].to_numpy()
    coef, *_ = np.linalg.lstsq(X_train[:, [0, 2, 3]], y_train, rcond=None)
    te_hours = test.index.hour.to_numpy()
    pred_c = test["era5"] + coef[0] + coef[1] * np.sin(2 * np.pi * te_hours / 24) + coef[2] * np.cos(2 * np.pi * te_hours / 24)
    results["test_2026"].append(evaluate(test, pred_c, "C_diurnal_harmonic"))
    results["model_C_coefficients"] = [round(float(c), 4) for c in coef]

    # Reverse robustness: train 2026 -> test 2025
    bias_2026 = float((test["station"] - test["era5"]).mean())
    results["constant_bias_train_2026_c"] = round(bias_2026, 3)
    results["test_2025_reverse"] = [
        evaluate(pairs[2025], pairs[2025]["era5"], "A_raw_era5"),
        evaluate(pairs[2025], pairs[2025]["era5"] + bias_2026, "B_constant_bias_from_2026"),
    ]

    for year, pair in pairs.items():
        pair.to_csv(RESULTS / f"pairs_{year}.csv")

    (RESULTS / "calibration_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
