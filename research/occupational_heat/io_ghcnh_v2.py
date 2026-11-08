"""Phase 2.3 — GHCNh (official new product) Parquet reader + hourly matcher.

Distinct from the legacy ISD reader (io_ghcnh.py, which parses the old
noaa-global-hourly-pds ISD CSV format and is retained as historical).

GHCNh Parquet (noaa-ghcnh-pds S3, by-year) carries:
  DATE            ISO UTC instant of the observation
  temperature     °C (already converted), with _Quality_Code / _Report_Type
  dew_point_temperature, wind_direction/speed, ...

Hourly matching strategy (fixed BEFORE looking at 2026 results, Task B):
  Scheme B (standard): for each requested UTC hour, take the report whose
  DATE is closest to the hour instant, within a tolerance of ±30 minutes.
  Scheme A (legacy):   truncate to the first report in the hour (Phase 2.2
  ISD behaviour, kept for the historical comparison).
  Scheme C (strict):   only reports within ±10 minutes of the hour.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

_SCHEME_TOLERANCE_MIN = {"A": None, "B": 30, "C": 10}
_SCHEME_PREFER = {"A": "first", "B": "closest", "C": "closest"}


def read_ghcnh_parquet(parquet_path: Path) -> pd.DataFrame:
    frame = pd.read_parquet(parquet_path)
    frame["time_utc"] = pd.to_datetime(frame["DATE"], utc=True, errors="coerce")
    for col in ("temperature", "dew_point_temperature"):
        if col in frame.columns:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    return frame.dropna(subset=["time_utc"]).sort_values("time_utc")


def hourly_series(
    frame: pd.DataFrame,
    scheme: str = "B",
    value_col: str = "temperature",
) -> tuple[pd.Series, dict]:
    """Reduce sub-hourly reports to one value per UTC hour under the scheme."""
    if scheme not in _SCHEME_TOLERANCE_MIN:
        raise ValueError(f"unknown scheme: {scheme}")
    tol_min = _SCHEME_TOLERANCE_MIN[scheme]
    prefer = _SCHEME_PREFER[scheme]
    work = frame.dropna(subset=[value_col]).copy()
    work["hour_utc"] = work["time_utc"].dt.floor("h")
    work["offset_min"] = (work["time_utc"] - work["hour_utc"]).abs().dt.total_seconds() / 60
    diagnostics: dict = {"reports_total": int(len(work)), "scheme": scheme}
    if tol_min is not None:
        work = work[work["offset_min"] <= tol_min]
    diagnostics["reports_after_tolerance"] = int(len(work))
    if work.empty:
        return pd.Series(dtype=float), diagnostics
    if prefer == "closest":
        work = work.sort_values(["hour_utc", "offset_min", "time_utc"])
        picked = work.groupby("hour_utc", as_index=True).first()
    else:
        picked = work.groupby("hour_utc", as_index=True).first()
    diagnostics["hours_with_report"] = int(len(picked))
    diagnostics["max_offset_min"] = float(work["offset_min"].max())
    series = picked[value_col].astype(float)
    series.index = pd.DatetimeIndex(series.index, tz="UTC")
    return series.sort_index(), diagnostics
