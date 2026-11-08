"""Phase 2.2 Task C — hypothetical outdoor work-shift exposure proxy.

SCOPE (read before extending):
  * Hypothetical shift windows are RESEARCH SCENARIOS, not observations of
    real construction schedules.
  * Outputs are ENVIRONMENTAL heat-load proxies only: mean air temperature,
    peak temperature, and hours above stated thresholds, per window, in
    LOCAL time (Asia/Shanghai = UTC+8) for interpretability.
  * This module MUST NOT produce health-risk probabilities, WBGT, mortality,
    productivity, or policy-effect numbers. Personal exposure, metabolic
    load and heat strain are out of scope by design.
"""
from __future__ import annotations

import pandas as pd

LOCAL_TZ = "Asia/Shanghai"

DEFAULT_WINDOWS = {
    "early_0600_1000": (6, 10),
    "standard_0800_1200": (8, 12),
    "afternoon_1300_1700": (13, 17),
    "late_1500_1900": (15, 19),
}
HOT_THRESHOLDS_C = (32.0, 35.0)


def _localize(series: pd.Series) -> pd.Series:
    index = series.index
    if index.tzinfo is None:
        index = index.tz_localize("UTC")
    else:
        index = index.tz_convert("UTC")
    return pd.Series(series.to_numpy(), index=index.tz_convert(LOCAL_TZ))


def window_exposure(hourly_c: pd.Series, windows: dict | None = None) -> pd.DataFrame:
    """Compare environmental heat-load proxies across hypothetical windows."""
    local = _localize(hourly_c).dropna()
    windows = windows or DEFAULT_WINDOWS
    rows = []
    for name, (start_hour, end_hour) in windows.items():
        subset = local[(local.index.hour >= start_hour) & (local.index.hour < end_hour)]
        if subset.empty:
            continue
        row = {
            "window": name,
            "local_hours": f"{start_hour:02d}:00-{end_hour:02d}:00",
            "n_hours": len(subset),
            "mean_temp_c": round(float(subset.mean()), 2),
            "peak_temp_c": round(float(subset.max()), 2),
            "hours_ge_32c": int((subset >= HOT_THRESHOLDS_C[0]).sum()),
            "hours_ge_35c": int((subset >= HOT_THRESHOLDS_C[1]).sum()),
            "share_ge_32c": round(float((subset >= HOT_THRESHOLDS_C[0]).mean()), 4),
            "share_ge_35c": round(float((subset >= HOT_THRESHOLDS_C[1]).mean()), 4),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def pairwise_contrast(table: pd.DataFrame, baseline: str, compare: str) -> dict:
    """Mean-temperature contrast between two hypothetical windows."""
    base = table[table["window"] == baseline]
    comp = table[table["window"] == compare]
    if base.empty or comp.empty:
        return {"error": "window not present"}
    return {
        "baseline_window": baseline,
        "compare_window": compare,
        "mean_temp_diff_c": round(float(comp.iloc[0]["mean_temp_c"] - base.iloc[0]["mean_temp_c"]), 2),
        "peak_temp_diff_c": round(float(comp.iloc[0]["peak_temp_c"] - base.iloc[0]["peak_temp_c"]), 2),
        "hours_ge_35c_diff": int(comp.iloc[0]["hours_ge_35c"] - base.iloc[0]["hours_ge_35c"]),
        "scope": "environmental heat-load proxy only; no health-risk or productivity claims",
    }
