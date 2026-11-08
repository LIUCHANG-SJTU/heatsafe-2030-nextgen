"""Phase 2.2 Task B — observation vs reanalysis pairing and error metrics.

All metrics are computed on strictly hour-aligned UTC pairs. Autocorrelation
is reported honestly: adjacent hours are NOT independent samples, so the
effective sample size (n_eff via lag-1 AR(1) approximation) is computed and
reported next to the raw pair count.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class PairingResult:
    pairs: pd.DataFrame           # columns: station_c, era5_c, residual_c
    n_pairs: int
    n_eff: int                    # lag-1 AR(1) effective sample size
    lag1_autocorr: float | None
    coverage_class: str           # FULL / PARTIAL vs requested window


def pair_hourly(station_hours: pd.Series, era5_hours: pd.Series) -> PairingResult:
    """Inner-join two UTC hourly series (°C) on their timestamps."""
    station = station_hours.dropna()
    era5 = era5_hours.dropna()
    joined = pd.DataFrame({"station_c": station, "era5_c": era5}).dropna()
    joined["residual_c"] = joined["station_c"] - joined["era5_c"]
    residuals = joined["residual_c"]
    lag1 = residuals.autocorr(lag=1) if len(residuals) > 2 else None
    n_eff = (
        int(len(residuals) * (1 - lag1) / (1 + lag1))
        if lag1 is not None and lag1 < 1
        else len(residuals)
    )
    return PairingResult(
        pairs=joined,
        n_pairs=len(joined),
        n_eff=max(1, n_eff),
        lag1_autocorr=round(float(lag1), 4) if lag1 is not None else None,
        coverage_class="UNASSESSED",
    )


def metrics(pairs: pd.DataFrame, n_eff: int) -> dict:
    residuals = pairs["residual_c"]
    n = len(residuals)
    if n == 0:
        return {"n_pairs": 0}
    mae = residuals.abs().mean()
    rmse = math.sqrt((residuals ** 2).mean())
    mbe = residuals.mean()
    centered_s = pairs["station_c"] - pairs["station_c"].mean()
    centered_e = pairs["era5_c"] - pairs["era5_c"].mean()
    denom = math.sqrt(float((centered_s ** 2).sum()) * float((centered_e ** 2).sum()))
    pearson = float((centered_s * centered_e).sum() / denom) if denom else float("nan")
    amplitude_station = float(pairs["station_c"].max() - pairs["station_c"].min())
    amplitude_era5 = float(pairs["era5_c"].max() - pairs["era5_c"].min())
    hottest_station_hour = pairs["station_c"].idxmax()
    hottest_bias = float(pairs.loc[hottest_station_hour, "residual_c"])
    return {
        "n_pairs": n,
        "n_effective_ar1": n_eff,
        "mae_c": round(float(mae), 3),
        "rmse_c": round(float(rmse), 3),
        "mean_bias_error_c": round(float(mbe), 3),
        "pearson_r": round(pearson, 4),
        "station_diurnal_amplitude_c": round(amplitude_station, 2),
        "era5_diurnal_amplitude_c": round(amplitude_era5, 2),
        "hottest_pair_hour_utc": str(hottest_station_hour),
        "hottest_hour_residual_c": round(hottest_bias, 3),
        "note": "adjacent hours are autocorrelated; n_effective_ar1 is the honest sample size for any interval estimate",
    }
