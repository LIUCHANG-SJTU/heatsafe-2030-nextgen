"""Phase 2.4.1 A3 — acceptance QC for freshly downloaded ERA5-Land NetCDF.

Every corrected download must pass programmatic acceptance BEFORE it may
feed the calibration experiment:
  * timestamps unique, strictly hourly, and EXACTLY the requested window
    (no phantom cartesian dates — the 12-day bug must be detectable);
  * the returned lat/lon coordinate axes lie inside the requested box
    (after longitude normalization) — a 3599-value longitude ring cannot
    pass silently;
  * t2m coverage is complete over the window (or the gap is reported);
  * longitude convention (negative / 0..360) is recorded, normalized.
Nothing here interpolates, extrapolates, or fills: gaps stay NaN.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Optional


def _normalize_all(lons) -> list[float]:
    out = []
    for value in lons:
        v = float(value)
        while v < -180.0:
            v += 360.0
        while v >= 180.0:
            v -= 360.0
        out.append(v)
    return out


def validate_downloaded_netcdf(
    nc_path: Path,
    requested_area: dict,
    window_start_utc: dt.datetime,
    window_end_utc: dt.datetime,
    variable: str = "t2m",
) -> dict:
    """Full acceptance check. Raises RuntimeError on any violation; returns
    a QC report (passed=True) with the normalized grid and coverage stats."""
    import xarray as xr  # noqa: F401 — dependency error surfaces loudly

    dataset = xr.open_dataset(nc_path)

    # -- time axis ------------------------------------------------------
    time_key = "valid_time" if "valid_time" in dataset.dims else "time"
    times = dataset[time_key].values
    stamps = [
        dt.datetime.fromtimestamp(t.astype("datetime64[s]").astype(int), tz=dt.timezone.utc)
        for t in times
    ]
    unique = sorted(set(stamps))
    if len(unique) != len(stamps):
        raise RuntimeError(f"{nc_path.name}: duplicate timestamps in download")
    expected = []
    cursor = window_start_utc
    while cursor <= window_end_utc:
        expected.append(cursor)
        cursor += dt.timedelta(hours=1)
    missing = [str(t) for t in expected if t not in unique]
    extra = [str(t) for t in unique if t not in set(expected)]
    if missing:
        raise RuntimeError(f"{nc_path.name}: window INCOMPLETE — {len(missing)} missing hours, e.g. {missing[:3]}")
    if extra:
        raise RuntimeError(
            f"{nc_path.name}: {len(extra)} timestamps OUTSIDE the requested window "
            f"(cartesian month×day bug or wrong window), e.g. {extra[:3]}"
        )

    # -- grid axes against the requested box ---------------------------
    lats = [float(v) for v in dataset["latitude"].values]
    lons_raw = [float(v) for v in dataset["longitude"].values]
    lons = _normalize_all(lons_raw)
    raw_convention = (
        "negative_beyond_-180" if any(v < -180.0 for v in lons_raw)
        else "zero_to_360" if any(v > 180.0 for v in lons_raw)
        else "minus180_to_180"
    )
    inside = [
        requested_area["south"] - 1e-6 <= la <= requested_area["north"] + 1e-6
        and requested_area["west"] - 1e-6 <= lo <= requested_area["east"] + 1e-6
        for la, lo in zip([la for la in lats for _ in lons], [lo for _ in lats for lo in lons])
    ]
    if not all(inside):
        raise RuntimeError(
            f"{nc_path.name}: returned grid extends OUTSIDE the requested area "
            f"N={requested_area['north']} W={requested_area['west']} "
            f"S={requested_area['south']} E={requested_area['east']} — "
            f"lat[{min(lats)}, {max(lats)}] lon_norm[{min(lons)}, {max(lons)}]"
        )

    # -- variable coverage ---------------------------------------------
    if variable not in dataset:
        raise RuntimeError(f"{nc_path.name}: variable {variable} absent from download")
    field = dataset[variable]
    if "expver" in field.dims:
        slices = [field.isel(expver=int(e), drop=True) for e in field.expver.values]
        merged = slices[0]
        for piece in slices[1:]:
            merged = merged.combine_first(piece)
        field = merged
    valid = int(field.notnull().sum())
    total = int(field.size)
    if valid == 0:
        raise RuntimeError(f"{nc_path.name}: {variable} entirely NaN — unusable download")

    return {
        "file": str(nc_path),
        "passed": True,
        "n_timestamps": len(stamps),
        "window_complete": True,
        "extra_timestamps": 0,
        "latitude_axis": sorted(set(lats)),
        "longitude_axis_normalized": sorted(set(lons)),
        "longitude_axis_raw_min": min(lons_raw),
        "longitude_convention": raw_convention,
        "n_grid_cells": len(lats) * len(lons),
        "variable": variable,
        "valid_cells": valid,
        "total_cells": total,
        "coverage_fraction": round(valid / total, 4),
        "expver_merged": "expver" in dataset.dims,
    }


def audit_grid_points(
    nc_path: Path,
    station: dict,
    variable: str = "t2m",
) -> dict:
    """Task B spatial audit: enumerate EVERY candidate grid cell in the
    corrected file with its true great-circle distance to the station and
    its valid-value coverage, then select the nearest VALID cell.

    Replaces the Phase 2.3.1/2.4 'nearest valid' pick made over a corrupted
    extraction, and settles with evidence whether 120.4E / 120.5E (or the
    x.x5-offset neighbors) exist in the official grid.
    """
    import math

    import xarray as xr

    dataset = xr.open_dataset(nc_path)
    field = dataset[variable]
    if "expver" in field.dims:
        slices = [field.isel(expver=int(e), drop=True) for e in field.expver.values]
        merged = slices[0]
        for piece in slices[1:]:
            merged = merged.combine_first(piece)
        field = merged
    lats = [float(v) for v in field["latitude"].values]
    lons_raw = [float(v) for v in field["longitude"].values]
    r_km = 6371.0088
    candidates = []
    for la in lats:
        for lo_raw in lons_raw:
            lo = lo_raw
            while lo < -180.0:
                lo += 360.0
            while lo >= 180.0:
                lo -= 360.0
            p1, p2 = math.radians(station["lat"]), math.radians(la)
            dp = p2 - p1
            dl = math.radians(lo - station["lon"])
            h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
            dist = 2 * r_km * math.asin(math.sqrt(h))
            cell = field.sel(latitude=la, longitude=lo_raw)
            valid = int(cell.notnull().sum())
            candidates.append({
                "lat": la, "lon_raw": lo_raw, "lon_normalized": round(lo, 4),
                "distance_km": round(dist, 2), "valid_hours": valid,
            })
    valid_cells = [c for c in candidates if c["valid_hours"] > 0]
    empty_cells = [c for c in candidates if c["valid_hours"] == 0]
    if not valid_cells:
        raise RuntimeError(f"{nc_path.name}: no grid cell carries any valid {variable}")
    nearest = min(valid_cells, key=lambda c: (c["distance_km"], c["lat"], c["lon_normalized"]))
    nearest_all = min(candidates, key=lambda c: (c["distance_km"], c["lat"], c["lon_normalized"]))
    audit = {
        "file": str(nc_path),
        "station": station,
        "n_candidates": len(candidates),
        "n_valid_cells": len(valid_cells),
        "n_all_nan_cells": len(empty_cells),
        "candidates_sorted_by_distance": sorted(candidates, key=lambda c: c["distance_km"]),
        "nearest_valid_cell": nearest,
        "nearest_cell_ignoring_validity": nearest_all,
        "nearest_valid_distance_km": nearest["distance_km"],
        "longitude_convention_note": (
            "raw values may use any CDS convention; distances computed on "
            "normalized longitudes by haversine on WGS84"
        ),
    }
    return audit
