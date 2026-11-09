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


def _match_to_targets_fast(
    work: pd.DataFrame,
    targets: pd.DatetimeIndex,
    tol_min: int,
    value_col: str,
    one_to_one: bool,
) -> tuple[pd.Series, dict]:
    """Vectorised twin of the original per-row scan (identical results)."""
    import numpy as np

    times = work["time_utc"].astype("int64").to_numpy()  # int64 ns, sorted
    values = work[value_col].to_numpy(dtype=float)
    fm15 = work["is_fm15"].to_numpy()
    tol_ns = int(tol_min * 60 * 1_000_000_000)
    used = np.zeros(len(work), dtype=bool)
    matched: dict = {}
    unmatched_targets: list[str] = []
    trace: list[dict] = []
    cross_day = 0
    for target in targets:
        t_ns = target.value
        lo = np.searchsorted(times, t_ns - tol_ns, side="left")
        hi = np.searchsorted(times, t_ns + tol_ns, side="right")
        best = None
        for i in range(lo, hi):
            if one_to_one and used[i]:
                continue
            offset = abs(times[i] - t_ns) / 60 / 1e9  # minutes
            key = (offset, times[i], 0 if fm15[i] else 1, values[i])
            if best is None or key < best[0]:
                best = (key, i, offset)
        if best is None:
            unmatched_targets.append(str(target))
            trace.append({"target_utc": str(target), "matched": False})
            continue
        _, i, offset = best
        used[i] = True
        row_time = pd.Timestamp(times[i], tz="UTC")
        if row_time.date() != target.date():
            cross_day += 1
        matched[target] = float(values[i])
        trace.append({
            "target_utc": str(target), "matched": True,
            "report_time_utc": str(row_time), "offset_min": round(offset, 1),
            "report_type": "FM15" if fm15[i] else "FM16/other",
            "value_c": float(values[i]),
        })
    series = pd.Series(
        {pd.Timestamp(t): v for t, v in matched.items()},
        index=pd.DatetimeIndex(list(matched.keys()), tz="UTC"),
    ).sort_index()
    offsets = [e["offset_min"] for e in trace if e["matched"]]
    diagnostics = {
        "scheme": "B" if tol_min == 30 else ("C" if tol_min == 10 else str(tol_min)),
        "targets": len(targets),
        "matched": len(matched),
        "unmatched_targets": unmatched_targets,
        "unmatched_targets_count": len(unmatched_targets),
        "reports_total_in_file": int(len(work)),
        "reports_used": int(used.sum()),
        "duplicate_reports_reused": 0 if one_to_one else None,
        "cross_day_matches": cross_day,
        "offset_distribution_min": {str(k): v for k, v in pd.Series(offsets).value_counts().items()} if offsets else {},
        "max_offset_min": max(offsets) if offsets else None,
        "one_to_one": one_to_one,
        "trace": trace,
        "fast_path": True,
    }
    return series, diagnostics


def match_to_targets(
    frame: pd.DataFrame,
    targets: pd.DatetimeIndex,
    scheme: str = "B",
    value_col: str = "temperature",
    one_to_one: bool = True,
    fast: bool = True,
) -> tuple[pd.Series, dict]:
    """Phase 2.3.1 P0-A: nearest-to-TARGET matching (fixes the floor bug).

    Phase 2.3's hourly_series assigned each report to floor-hour and measured
    distance to that floor — a 02:50 report could never join the 03:00 target.
    This matcher instead evaluates |report_time − target_time| against the
    EXPLICIT target axis (e.g. the 144 frozen ERA5 valid instants), allowing
    cross-hour and cross-day matches, one-to-one (a report consumed by one
    target is removed from the pool), with deterministic tie-breaking:
    (offset, report_time, FM15-before-FM16, then value order).

    Schemes: A legacy floor replication handled by hourly_series(); B ±30 min
    nearest-to-target; C ±10 min nearest-to-target.
    fast=True (default, Phase 2.5) uses a vectorised scan with identical
    semantics; fast=False reproduces the original row-by-row path.
    Returns (series over targets, diagnostics with a per-target trace).
    """
    if scheme == "A":
        raise ValueError("scheme A is the legacy floor matcher: use hourly_series() for exact Phase 2.3 reproduction")
    tol_min = _SCHEME_TOLERANCE_MIN[scheme]
    work = frame.dropna(subset=[value_col]).copy().sort_values(["time_utc", value_col])
    work["is_fm15"] = work.get("temperature_Report_Type", pd.Series(["FM15"] * len(work), index=work.index)).astype(str).eq("FM15")
    # Phase 2.5: vectorised fast path. Semantics are IDENTICAL to the
    # original row-by-row scan (one-to-one, greedy chronological targets,
    # ties by (offset, report_time, FM15-first, then value)); verified by
    # test_match_to_targets_fast_path_identical.
    if fast:
        return _match_to_targets_fast(work, targets, tol_min, value_col, one_to_one)
    matched: dict[pd.Timestamp, dict] = {}
    used: set[int] = set()
    unmatched_targets: list[str] = []
    trace: list[dict] = []
    cross_day = 0
    for target in targets:
        best = None
        for idx, row in work.iterrows():
            if one_to_one and idx in used:
                continue
            offset = abs((row["time_utc"] - target).total_seconds()) / 60
            if offset > tol_min:
                continue
            key = (offset, row["time_utc"], 0 if row["is_fm15"] else 1)
            if best is None or key < best[0]:
                best = (key, idx, row, offset)
        if best is None:
            unmatched_targets.append(str(target))
            trace.append({"target_utc": str(target), "matched": False})
            continue
        _, idx, row, offset = best
        used.add(idx)
        if row["time_utc"].date() != target.date():
            cross_day += 1
        matched[target] = float(row[value_col])
        trace.append({
            "target_utc": str(target), "matched": True,
            "report_time_utc": str(row["time_utc"]), "offset_min": round(offset, 1),
            "report_type": "FM15" if row["is_fm15"] else "FM16/other",
            "value_c": float(row[value_col]),
        })
    series = pd.Series(
        {pd.Timestamp(t): value for t, value in matched.items()},
        index=pd.DatetimeIndex(list(matched.keys()), tz="UTC"),
    ).sort_index()
    offsets = [entry["offset_min"] for entry in trace if entry["matched"]]
    diagnostics = {
        "scheme": scheme,
        "targets": len(targets),
        "matched": len(matched),
        "unmatched_targets": unmatched_targets,
        "unmatched_targets_count": len(unmatched_targets),
        "reports_total_in_file": int(len(frame)),
        "reports_used": len(used),
        "duplicate_reports_reused": 0 if one_to_one else None,
        "cross_day_matches": cross_day,
        "offset_distribution_min": {str(k): v for k, v in pd.Series(offsets).value_counts().items()} if offsets else {},
        "max_offset_min": max(offsets) if offsets else None,
        "one_to_one": one_to_one,
        "trace": trace,
    }
    return series, diagnostics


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
