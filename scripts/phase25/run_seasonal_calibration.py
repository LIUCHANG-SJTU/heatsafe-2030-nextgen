#!/usr/bin/env python3
"""Phase 2.5 Tasks C+D — cross-year calibration generalisation experiment
on the frozen seasonal_v1 dataset.

LOCKED PROTOCOL (written before any evaluation run):
  splits   DEV-TRAIN=2023, MODEL-SELECT=2024, TEST=2025, FINAL-CHECK=2026
  exposure 2025-07-27..08-01 and 2026-07-27..08-01 are EXPOSED windows
           (used in Phases 2.2-2.4.1 development) — reported separately
  models   A raw ERA5; B ERA5+constant bias; C ERA5+bias+diurnal sin/cos.
           Model D (linear response) NOT adopted — declared here, per
           parsimony and C's demonstrated null result.
  selection Only rule: pick the model with the lowest MAE on the 2024
           model-selection year (trained on 2023). This choice is made
           ONCE, before 2025/2026 metrics are computed; no metric on any
           test year may feed back into model choice.
  metrics  MAE/RMSE/MBE/Pearson r (correlation.py); monthly; local
           day(06-18)/night; 32/35 °C confusion; hot-day and extreme-
           hour errors; day-level block bootstrap (1000 resamples) for
           MAE(A)−MAE(B) on each test year.
  ablation training lengths 6/14/30/60/full-summer days cut from the
           start of the TRAIN year, all evaluated on the SAME test
           window (2025 summer, exposed window excluded in a parallel
           column); bias-convergence curve included.

Outputs: results/phase25/{model_selection.json,
cross_year_evaluation.json, training_length_ablation.csv,
predictions_<year>.csv, uncertainty.json, *.png}
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from occupational_heat.correlation import pearson_r_series  # noqa: E402

DATASET = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1"
RESULTS = REPO / "research" / "occupational_heat" / "results" / "phase25"
LOCAL_TZ = "Asia/Shanghai"
TRAIN_YEAR, SELECT_YEAR, TEST_YEAR, CHECK_YEAR = 2023, 2024, 2025, 2026
EXPOSED = {2025: ("2025-07-27", "2025-08-01"), 2026: ("2026-07-27", "2026-08-01")}
TRAIN_LENGTHS = (6, 14, 30, 60, None)  # None = full summer
N_BOOTSTRAP = 1000
RNG_SEED = 20250601


def load_pairs(year: int) -> pd.DataFrame:
    frame = pd.read_csv(DATASET / f"pairs_{year}.csv")
    frame["era5_time"] = pd.to_datetime(frame["era5_valid_time_utc"], utc=True)
    frame = frame.set_index("era5_time").sort_index()
    frame["local_date"] = frame["local_date"].astype(str)
    return frame


def evaluate(pred: pd.Series, obs: pd.Series, local: pd.Series) -> dict:
    joined = pd.DataFrame({"obs": obs, "pred": pred, "local_date": local}).dropna()
    resid = joined["obs"] - joined["pred"]
    r = pearson_r_series(joined["obs"], joined["pred"])
    out = {
        "n_hours": int(len(joined)),
        "n_days": int(joined["local_date"].nunique()),
        "mae_c": round(float(resid.abs().mean()), 3),
        "rmse_c": round(float(math.sqrt((resid ** 2).mean())), 3),
        "mbe_c": round(float(resid.mean()), 3),
        "pearson_r": round(r, 4) if r is not None else None,
    }
    for th in (32.0, 35.0):
        actual = joined["obs"] >= th
        pred_b = joined["pred"] >= th
        tp = int((pred_b & actual).sum()); fp = int((pred_b & ~actual).sum())
        tn = int((~pred_b & ~actual).sum()); fn = int((~pred_b & actual).sum())
        out[f"th{th:.0f}"] = {"tp": tp, "fp": fp, "tn": tn, "fn": fn,
                              "precision": round(tp / (tp + fp), 4) if tp + fp else None,
                              "recall": round(tp / (tp + fn), 4) if tp + fn else None}
    day_mask = (joined.index.hour >= 6) & (joined.index.hour < 18)
    for name, mask in (("day", day_mask), ("night", ~day_mask)):
        sub = resid[mask]
        out[f"{name}_mae_c"] = round(float(sub.abs().mean()), 3) if len(sub) else None
    return out


def fit_bias(train: pd.DataFrame) -> float:
    return float((train["station_temperature_c"] - train["era5_temperature_c"]).mean())


def fit_harmonic(train: pd.DataFrame) -> np.ndarray:
    hours = train.index.hour.to_numpy()
    resid = (train["station_temperature_c"] - train["era5_temperature_c"]).to_numpy()
    design = np.column_stack([np.ones(len(hours)),
                              np.sin(2 * np.pi * hours / 24),
                              np.cos(2 * np.pi * hours / 24)])
    coef, *_ = np.linalg.lstsq(design, resid, rcond=None)
    return coef


def predict(model: str, test: pd.DataFrame, bias: float | None = None,
            coef: np.ndarray | None = None) -> pd.Series:
    base = test["era5_temperature_c"]
    if model == "A":
        return base
    if model == "B":
        return base + bias
    hours = test.index.hour.to_numpy()
    return base + coef[0] + coef[1] * np.sin(2 * np.pi * hours / 24) + coef[2] * np.cos(2 * np.pi * hours / 24)


def day_bootstrap_mae_diff(obs: pd.Series, pred_a: pd.Series, pred_b: pd.Series,
                           local: pd.Series) -> dict:
    joined = pd.DataFrame({"obs": obs, "a": pred_a, "b": pred_b,
                           "d": local}).dropna()
    days = joined["d"].unique()
    diffs = []
    rng = np.random.default_rng(RNG_SEED)
    per_day = {d: (joined[joined["d"] == d],) for d in days}
    for _ in range(N_BOOTSTRAP):
        sample_days = rng.choice(days, size=len(days), replace=True)
        mae_a, mae_b, n = [], [], 0
        for d in sample_days:
            block = per_day[d][0]
            r_a = block["obs"] - block["a"]
            r_b = block["obs"] - block["b"]
            mae_a.append(float(r_a.abs().mean()))
            mae_b.append(float(r_b.abs().mean()))
            n += len(block)
        diffs.append(sum(mae_a) / len(mae_a) - sum(mae_b) / len(mae_b))  # MAE(A)−MAE(B)
    diffs = np.sort(np.array(diffs))
    lo, hi = diffs[int(0.025 * len(diffs))], diffs[int(0.975 * len(diffs))]
    return {"mae_advantage_c": round(float(np.mean(diffs)), 4),
            "ci95_c": [round(float(lo), 4), round(float(hi), 4)],
            "note": "day-level block bootstrap, 1000 resamples; positive = B better"}


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    data = {y: load_pairs(y) for y in (TRAIN_YEAR, SELECT_YEAR, TEST_YEAR, CHECK_YEAR)}

    # ---- stage 1: model selection on 2024 (train 2023) ONLY -------------
    bias = fit_bias(data[TRAIN_YEAR])
    coef = fit_harmonic(data[TRAIN_YEAR])
    sel_eval = {
        "A": evaluate(data[SELECT_YEAR]["era5_temperature_c"],
                      data[SELECT_YEAR]["station_temperature_c"],
                      data[SELECT_YEAR]["local_date"]),
        "B": evaluate(predict("B", data[SELECT_YEAR], bias=bias),
                      data[SELECT_YEAR]["station_temperature_c"],
                      data[SELECT_YEAR]["local_date"]),
        "C": evaluate(predict("C", data[SELECT_YEAR], coef=coef),
                      data[SELECT_YEAR]["station_temperature_c"],
                      data[SELECT_YEAR]["local_date"]),
    }
    chosen = min(sel_eval, key=lambda m: sel_eval[m]["mae_c"])
    selection = {"train_year": TRAIN_YEAR, "select_year": SELECT_YEAR,
                 "metrics": sel_eval, "chosen_model": chosen,
                 "rule": "lowest MAE on select year; decided before any test-year metric was computed"}
    (RESULTS / "model_selection.json").write_text(json.dumps(selection, ensure_ascii=False, indent=2), encoding="utf-8")
    print("model selection (train 2023 -> select 2024):", json.dumps({m: v["mae_c"] for m, v in sel_eval.items()}), "-> chosen:", chosen)

    # ---- stage 2: evaluation on test years with the LOCKED choice -------
    evaluation = {"protocol": selection["rule"], "chosen_model": chosen, "years": {}}
    for year in (TEST_YEAR, CHECK_YEAR):
        frame = data[year]
        exp_start, exp_end = EXPOSED[year]
        exp_mask = (frame.index >= pd.Timestamp(f"{exp_start}T00:00Z")) & (frame.index <= pd.Timestamp(f"{exp_end}T23:00Z"))
        sub_sets = {"full_summer": frame, "exposed_6day_window": frame[exp_mask],
                    "non_exposed_summer": frame[~exp_mask]}
        year_out = {}
        for sub_name, sub in sub_sets.items():
            year_out[sub_name] = {
                "A": evaluate(sub["era5_temperature_c"], sub["station_temperature_c"], sub["local_date"]),
                chosen: evaluate(predict(chosen, sub, bias=bias, coef=coef),
                                 sub["station_temperature_c"], sub["local_date"]),
            }
        pred = predict(chosen, frame, bias=bias, coef=coef)
        pd.DataFrame({"station_c": frame["station_temperature_c"],
                      "era5_raw_c": frame["era5_temperature_c"],
                      "pred_c": pred, "local_date": frame["local_date"]}).to_csv(
                          RESULTS / f"predictions_{year}.csv")
        year_out["bootstrap_mae_diff_A_vs_chosen_full"] = day_bootstrap_mae_diff(
            frame["station_temperature_c"], frame["era5_temperature_c"], pred, frame["local_date"])
        evaluation["years"][str(year)] = year_out
        print(f"{year}: full A={year_out['full_summer']['A']['mae_c']} "
              f"{chosen}={year_out['full_summer'][chosen]['mae_c']} "
              f"| non-exposed A={year_out['non_exposed_summer']['A']['mae_c']} "
              f"{chosen}={year_out['non_exposed_summer'][chosen]['mae_c']}")
    (RESULTS / "cross_year_evaluation.json").write_text(
        json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- stage 3: training-length ablation (Task D) ---------------------
    rows = []
    test = data[TEST_YEAR]
    exp_start, exp_end = EXPOSED[TEST_YEAR]
    non_exp = test[~((test.index >= pd.Timestamp(f"{exp_start}T00:00Z")) &
                     (test.index <= pd.Timestamp(f"{exp_end}T23:00Z")))]
    full_train = data[TRAIN_YEAR]
    for length in TRAIN_LENGTHS:
        sub = full_train if length is None else full_train.iloc[:length * 24]
        b = fit_bias(sub)
        c = fit_harmonic(sub)
        for model in ("A", "B", "C"):
            pred = predict(model, non_exp, bias=b, coef=c)
            met = evaluate(pred, non_exp["station_temperature_c"], non_exp["local_date"])
            rows.append({"train_length_days": "full" if length is None else length,
                         "train_hours": int(len(sub)),
                         "bias_c": round(b, 4),
                         "model": model,
                         "test": "2025_non_exposed_summer", **met})
    ablation = pd.DataFrame(rows)
    ablation.to_csv(RESULTS / "training_length_ablation.csv", index=False)
    print(ablation[["train_length_days", "model", "mae_c", "mbe_c"]].to_string(index=False))

    # bias convergence across lengths (also on select year for stability)
    conv = []
    for length in TRAIN_LENGTHS:
        sub = full_train if length is None else full_train.iloc[:length * 24]
        conv.append({"train_length_days": "full" if length is None else length,
                     "bias_2023_c": round(fit_bias(sub), 4),
                     "bias_2024_c": round(fit_bias(data[SELECT_YEAR].iloc[:length * 24]) if length else fit_bias(data[SELECT_YEAR]), 4)})
    (RESULTS / "bias_convergence.json").write_text(
        json.dumps(conv, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
