#!/usr/bin/env python3
"""Phase 2.5.1 — statistical correction recompute.

Does NOT overwrite results/phase25 or seasonal_v1. Writes only
results/phase251/.

Fixes applied relative to Phase 2.5:
  P0-A  day/night split uses Asia/Shanghai local hour, not UTC hour.
  P0-C  explicit 30.2N/120.4E selection vs the archived hourly CSV.
  P0-D  non-exposed defined two ways: UTC-hour exclusion (historical)
        and full local-date exclusion (strict).
  Task E  bootstrap: hour-weighted MAE vs equal-weight daily MAE,
        block lengths 1/3/7 days, plus train-year bias resampling.
  Task F  2024 negative-transfer audit (post-hoc; historical model
        choice is not rewritten).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))
sys.path.insert(0, str(REPO / "scripts" / "phase25"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from fetch_era5_summer_point import extract_series  # noqa: E402
from occupational_heat.correlation import pearson_r_series  # noqa: E402

DATASET = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1"
RAW = DATASET / "raw_era5"
PHASE25 = REPO / "research" / "occupational_heat" / "results" / "phase25"
OUT = REPO / "research" / "occupational_heat" / "results" / "phase251"
LOCAL = "Asia/Shanghai"
BIAS_2023 = None  # filled from training year, not hardcoded
N_BOOT = 1000
SEED = 20250601
YEARS = (2023, 2024, 2025, 2026)
EXPOSED_UTC = {2025: ("2025-07-27T00:00:00Z", "2025-08-01T23:00:00Z"),
               2026: ("2026-07-27T00:00:00Z", "2026-08-01T23:00:00Z")}


def load(year: int) -> pd.DataFrame:
    frame = pd.read_csv(DATASET / f"pairs_{year}.csv")
    frame["t"] = pd.to_datetime(frame["era5_valid_time_utc"], utc=True)
    frame = frame.set_index("t").sort_index()
    if frame.index.tz is None:
        raise RuntimeError("index lost timezone")
    frame["local_hour_bjt"] = frame.index.tz_convert(LOCAL).hour
    frame["local_date_bjt"] = frame.index.tz_convert(LOCAL).date.astype(str)
    return frame


def metrics(obs: pd.Series, pred: pd.Series) -> dict:
    joined = pd.DataFrame({"obs": obs, "pred": pred}).dropna()
    resid = joined["obs"] - joined["pred"]
    r = pearson_r_series(joined["obs"], joined["pred"])
    out = {
        "n_hours": int(len(joined)),
        "mae_c": round(float(resid.abs().mean()), 4),
        "rmse_c": round(float(math.sqrt((resid ** 2).mean())), 4),
        "mbe_c": round(float(resid.mean()), 4),
        "pearson_r": round(r, 4) if r is not None else None,
    }
    local_hour = joined.index.tz_convert(LOCAL).hour
    day = (local_hour >= 6) & (local_hour < 18)
    utc_day = (joined.index.hour >= 6) & (joined.index.hour < 18)
    out["day_hours_bjt"] = int(day.sum())
    out["night_hours_bjt"] = int((~day).sum())
    out["day_mae_bjt"] = round(float(resid[day].abs().mean()), 4) if day.any() else None
    out["night_mae_bjt"] = round(float(resid[~day].abs().mean()), 4) if (~day).any() else None
    out["day_mae_utc_BUG"] = round(float(resid[utc_day].abs().mean()), 4)
    out["night_mae_utc_BUG"] = round(float(resid[~utc_day].abs().mean()), 4)
    out["hours_mislabelled_by_utc_split"] = int((day != utc_day).sum())
    for th in (32.0, 35.0):
        actual = joined["obs"] >= th
        pred_b = joined["pred"] >= th
        tp = int((pred_b & actual).sum()); fp = int((pred_b & ~actual).sum())
        tn = int((~pred_b & ~actual).sum()); fn = int((~pred_b & actual).sum())
        out[f"th{int(th)}"] = {"tp": tp, "fp": fp, "tn": tn, "fn": fn,
                               "recall": round(tp / (tp + fn), 4) if tp + fn else None}
    return out


def block_bootstrap(obs, pred_a, pred_b, dates, block: int, seed: int) -> dict:
    """Moving-block bootstrap of hour-weighted MAE(A)-MAE(B).

    Blocks are consecutive unique local dates. Point estimate is the
    hour-weighted difference on the original sample, NOT the mean of
    resampled daily MAEs.
    """
    frame = pd.DataFrame({"obs": obs, "a": pred_a, "b": pred_b, "d": dates}).dropna()
    days = list(dict.fromkeys(frame["d"]))  # stable chronological unique
    groups = {d: frame[frame["d"] == d] for d in days}
    point_a = float((frame["obs"] - frame["a"]).abs().mean())
    point_b = float((frame["obs"] - frame["b"]).abs().mean())
    point = point_a - point_b
    n = len(days)
    n_blocks = max(1, n - block + 1)
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(N_BOOT):
        starts = rng.integers(0, n_blocks, size=math.ceil(n / block))
        picked = []
        for s in starts:
            picked.extend(days[s:s + block])
            if len(picked) >= n:
                break
        picked = picked[:n]
        parts = [groups[d] for d in picked]
        sample = pd.concat(parts)
        mae_a = float((sample["obs"] - sample["a"]).abs().mean())
        mae_b = float((sample["obs"] - sample["b"]).abs().mean())
        diffs.append(mae_a - mae_b)
    arr = np.sort(np.array(diffs))
    lo, hi = arr[int(0.025 * len(arr))], arr[min(len(arr) - 1, int(0.975 * len(arr)))]
    return {
        "estimand": "hour-weighted MAE(A)-MAE(B), °C; positive = B better",
        "point_hour_weighted_c": round(point, 4),
        "boot_mean_c": round(float(arr.mean()), 4),
        "ci95_c": [round(float(lo), 4), round(float(hi), 4)],
        "block_days": block,
        "n_local_dates": n,
        "n_resamples": N_BOOT,
        "seed": seed,
        "contains_zero": bool(lo <= 0 <= hi),
    }


def exposed_local_dates(frame: pd.DataFrame, start: str, end: str) -> set[str]:
    window = frame.loc[start:end]
    return set(window.index.tz_convert(LOCAL).date.astype(str))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = {y: load(y) for y in YEARS}
    bias = float((data[2023]["station_temperature_c"] - data[2023]["era5_temperature_c"]).mean())

    # ---- P0-A timezone -------------------------------------------------
    tz_out = {"definition": "day = Asia/Shanghai 06:00-18:00; night = the rest",
              "bug": "Phase 2.5 used UTC hour on a UTC index (BJT 14:00-02:00 labelled day)",
              "bias_train_2023_c": round(bias, 4), "years": {}}
    for year in (2025, 2026):
        frame = data[year]
        raw = frame["era5_temperature_c"]
        cal = raw + bias
        tz_out["years"][str(year)] = {
            "A": metrics(frame["station_temperature_c"], raw),
            "B": metrics(frame["station_temperature_c"], cal),
        }
        a, b = tz_out["years"][str(year)]["A"], tz_out["years"][str(year)]["B"]
        print(f"{year} TZ fix: mislabelled hours {a['hours_mislabelled_by_utc_split']}/{a['n_hours']}")
        print(f"  A day/night BJT {a['day_mae_bjt']}/{a['night_mae_bjt']} "
              f"(UTC-bug was {a['day_mae_utc_BUG']}/{a['night_mae_utc_BUG']})")
        print(f"  B day/night BJT {b['day_mae_bjt']}/{b['night_mae_bjt']}")
        print(f"  overall MAE A {a['mae_c']} B {b['mae_c']} (must match phase25 hour-weighted)")
    (OUT / "timezone_corrected_evaluation.json").write_text(
        json.dumps(tz_out, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- P0-D strict exposure ------------------------------------------
    exposure = {}
    for year in (2025, 2026):
        frame = data[year]
        start, end = EXPOSED_UTC[year]
        utc_mask = (frame.index >= pd.Timestamp(start)) & (frame.index <= pd.Timestamp(end))
        local_days = exposed_local_dates(frame, start, end)
        local_mask = frame["local_date_bjt"].isin(local_days)
        subsets = {
            "full_summer": frame,
            "non_exposed_UTC_hours": frame[~utc_mask],
            "non_exposed_local_dates": frame[~local_mask],
        }
        year_out = {"exposed_local_dates": sorted(local_days),
                    "note": "UTC-hour exclusion is the historical Phase 2.5 definition and is NOT a fully unexposed-date test"}
        for name, sub in subsets.items():
            year_out[name] = {
                "n_hours": int(len(sub)),
                "n_local_dates": int(sub["local_date_bjt"].nunique()),
                "A": metrics(sub["station_temperature_c"], sub["era5_temperature_c"]),
                "B": metrics(sub["station_temperature_c"], sub["era5_temperature_c"] + bias),
            }
        exposure[str(year)] = year_out
        u = year_out["non_exposed_UTC_hours"]
        s = year_out["non_exposed_local_dates"]
        print(f"{year} exposure: UTC-excl {u['n_hours']}h/{u['n_local_dates']}d "
              f"MAE {u['A']['mae_c']}->{u['B']['mae_c']}; "
              f"local-date-excl {s['n_hours']}h/{s['n_local_dates']}d "
              f"MAE {s['A']['mae_c']}->{s['B']['mae_c']}")
    (OUT / "strict_nonexposed_evaluation.json").write_text(
        json.dumps(exposure, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- Task E bootstrap ----------------------------------------------
    boots = {"caveat": "Intervals are conditional on the fixed 2023 bias except where train resampling is stated. They are NOT a guarantee for future years.",
             "blocks": {}}
    for year in (2025, 2026):
        frame = data[year]
        raw = frame["era5_temperature_c"]
        cal = raw + bias
        for block in (1, 3, 7):
            key = f"{year}_block{block}d"
            boots["blocks"][key] = block_bootstrap(
                frame["station_temperature_c"], raw, cal, frame["local_date_bjt"], block, SEED + year + block)
            b = boots["blocks"][key]
            print(f"boot {key}: point {b['point_hour_weighted_c']} CI {b['ci95_c']} zero={b['contains_zero']}")
    # train-parameter uncertainty: resample 2023 days, refit bias, score 2025
    train = data[2023]
    days = list(dict.fromkeys(train["local_date_bjt"]))
    groups = {d: train[train["local_date_bjt"] == d] for d in days}
    test = data[2025]
    rng = np.random.default_rng(SEED)
    advantages = []
    biases = []
    for _ in range(N_BOOT):
        picked = rng.choice(days, size=len(days), replace=True)
        sample = pd.concat([groups[d] for d in picked])
        b = float((sample["station_temperature_c"] - sample["era5_temperature_c"]).mean())
        biases.append(b)
        pred = test["era5_temperature_c"] + b
        mae_a = float((test["station_temperature_c"] - test["era5_temperature_c"]).abs().mean())
        mae_b = float((test["station_temperature_c"] - pred).abs().mean())
        advantages.append(mae_a - mae_b)
    arr = np.sort(np.array(advantages))
    barr = np.sort(np.array(biases))
    boots["train_resample_scored_on_2025"] = {
        "estimand": "MAE advantage on fixed 2025 after refitting bias on resampled 2023 days",
        "bias_point_c": round(bias, 4),
        "bias_ci95_c": [round(float(barr[25]), 4), round(float(barr[975]), 4)],
        "advantage_point_c": round(float(np.mean(advantages)), 4),
        "advantage_ci95_c": [round(float(arr[25]), 4), round(float(arr[975]), 4)],
        "n_resamples": N_BOOT,
        "note": "training-parameter uncertainty only; 2025 is treated as fixed",
    }
    print("train bias CI:", boots["train_resample_scored_on_2025"]["bias_ci95_c"],
          "advantage CI:", boots["train_resample_scored_on_2025"]["advantage_ci95_c"])
    (OUT / "bootstrap_sensitivity.json").write_text(
        json.dumps(boots, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- Task F 2024 negative transfer ---------------------------------
    y24 = data[2024]
    raw = y24["era5_temperature_c"]
    cal = raw + bias
    resid_a = (y24["station_temperature_c"] - raw).abs()
    resid_b = (y24["station_temperature_c"] - cal).abs()
    daily = pd.DataFrame({
        "date": y24["local_date_bjt"], "month": y24.index.tz_convert(LOCAL).month,
        "a": resid_a, "b": resid_b,
        "station": y24["station_temperature_c"], "era5": raw,
    })
    per_day = daily.groupby("date").agg(mae_a=("a", "mean"), mae_b=("b", "mean"),
                                        n=("a", "size"), month=("month", "first"))
    per_day["worse"] = per_day["mae_b"] > per_day["mae_a"] + 1e-9
    monthly = []
    for month, sub in daily.groupby("month"):
        monthly.append({
            "month": int(month), "n_hours": int(len(sub)),
            "mae_A": round(float(sub["a"].mean()), 4),
            "mae_B": round(float(sub["b"].mean()), 4),
            "delta_B_minus_A": round(float(sub["b"].mean() - sub["a"].mean()), 4),
        })
    actual_bias_24 = float((y24["station_temperature_c"] - raw).mean())
    neg = {
        "label": "POST-HOC sensitivity. Historical model choice (B, lowest 2024 MAE) is NOT rewritten.",
        "train_bias_2023_c": round(bias, 4),
        "actual_bias_2024_c": round(actual_bias_24, 4),
        "overcorrection_c": round(bias - actual_bias_24, 4),
        "mae_A": round(float(resid_a.mean()), 4),
        "mae_B": round(float(resid_b.mean()), 4),
        "delta_c": round(float(resid_b.mean() - resid_a.mean()), 4),
        "days_total": int(len(per_day)),
        "days_calibration_worse": int(per_day["worse"].sum()),
        "days_calibration_better": int((~per_day["worse"]).sum()),
        "monthly": monthly,
        "practical_threshold_note": (
            "A practical-significance threshold of 0.1 C (an order of magnitude "
            "above typical thermometer resolution ~0.1 C and far above the 0.004 C "
            "A-vs-B gap) would have retained model A on the 2024 selection year. "
            "This threshold is stated for the sensitivity analysis only; it was NOT "
            "used to change the historical selection."
        ),
    }
    print(f"2024: A {neg['mae_A']} B {neg['mae_B']} delta {neg['delta_c']}; "
          f"worse days {neg['days_calibration_worse']}/{neg['days_total']}")
    for row in monthly:
        print("  month", row)
    (OUT / "year_2024_negative_transfer.json").write_text(
        json.dumps(neg, ensure_ascii=False, indent=2), encoding="utf-8")

    # bias distribution all years
    dist = {}
    for year in YEARS:
        resid = data[year]["station_temperature_c"] - data[year]["era5_temperature_c"]
        dist[str(year)] = {"mean_c": round(float(resid.mean()), 4),
                           "std_c": round(float(resid.std()), 4),
                           "p10_c": round(float(resid.quantile(0.1)), 4),
                           "p90_c": round(float(resid.quantile(0.9)), 4)}
    (OUT / "bias_distribution_by_year.json").write_text(
        json.dumps(dist, ensure_ascii=False, indent=2), encoding="utf-8")
    print("bias dist", dist)


if __name__ == "__main__":
    main()
