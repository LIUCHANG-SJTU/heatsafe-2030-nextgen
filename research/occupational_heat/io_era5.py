"""Phase 2.2 — ERA5-Land time-series reader for the research module.

Two input formats are supported, matching what actually exists in this repo:
  1. Frozen 2026 event parquet: DatetimeIndex(UTC) + temperature columns
     (verified in Phase 2.1: 144 hourly timestamps, no duplicates).
  2. Phase 2.2 NetCDF from CDS (era5_land_2025_window.nc): requires xarray +
     netcdf4 in the environment; if unavailable, the reader reports a clear
     dependency error instead of silently degrading.

All timestamps are normalized to UTC pandas DatetimeIndex.
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd


def read_era5_parquet(parquet_path: Path) -> pd.DataFrame:
    """Frozen 2026 event window: UTC hourly index, °C columns."""
    frame = pd.read_parquet(parquet_path)
    if not isinstance(frame.index, pd.DatetimeIndex):
        raise ValueError(f"{parquet_path.name}: expected DatetimeIndex, got {type(frame.index).__name__}")
    out = frame.copy()
    out.index = frame.index.tz_convert("UTC") if frame.index.tzinfo else frame.index.tz_localize("UTC")
    return out.sort_index()


def read_era5_netcdf(nc_path: Path) -> pd.DataFrame:
    """CDS NetCDF → UTC hourly DataFrame with t2m_c / dewpoint_c columns."""
    try:
        import xarray as xr  # noqa: F401
    except ImportError as error:
        raise RuntimeError(
            "xarray/netcdf4 are required to read the CDS NetCDF. "
            "Install them into the project venv: pip install xarray netcdf4"
        ) from error
    dataset = xr.open_dataset(nc_path)
    # newer CDS files concat expver (ERA5 legacy + ERA5T fast track); the two
    # slices cover complementary periods. Merge them (combine_first) so the
    # union of valid cells is available; NaN cells stay NaN — nothing invented.
    if "expver" in dataset.dims:
        merged = None
        for ev in dataset.expver.values:
            candidate = dataset.isel(expver=int(ev), drop=True)
            merged = candidate if merged is None else merged.combine_first(candidate)
        if merged is None or not merged["t2m"].notnull().any():
            raise RuntimeError("all expver slices are empty in " + str(nc_path))
        dataset = merged
    # Select the grid point NEAREST the GHCNh XIAOSHAN station — an area box
    # returns multiple cells and averaging them would invent a hybrid series.
    # CDS may return longitudes in a negative convention (e.g. 120.4E as
    # -239.6); normalize the request to the dataset's own longitude frame.
    station_lat, station_lon = 30.228333, 120.431667
    # CDS may return a longitude ring in a negative convention and with
    # padding cells that are entirely NaN; choose the NEAREST grid cell that
    # actually carries data for the requested variables.
    lats = dataset.latitude.values
    lons = dataset.longitude.values
    t2m = dataset["t2m"] if "t2m" in dataset else None
    best = None
    for la in lats:
        for lo in lons:
            lon_norm = float(lo) + 360.0 if float(lo) < -180 else float(lo)
            dist = (float(la) - station_lat) ** 2 + ((lon_norm - station_lon) * math.cos(math.radians(station_lat))) ** 2
            valid = 0
            if t2m is not None:
                cell = t2m.sel(latitude=float(la), longitude=float(lo))
                valid = int(cell.notnull().sum())
            key = (-valid, dist)  # prefer valid, then nearest
            if best is None or key < best[0]:
                best = (key, float(la), float(lo), lon_norm)
    if best is None:
        raise RuntimeError("no grid cells in dataset")
    _, sel_lat, sel_lon, lon_norm = best
    dataset = dataset.sel(latitude=sel_lat, longitude=sel_lon)
    nearest = {"latitude": sel_lat, "longitude": lon_norm}
    frame = dataset.to_dataframe()
    time_key = "valid_time" if "valid_time" in frame.index.names else "time"
    frame = frame.reset_index()
    series = pd.to_datetime(frame[time_key], utc=True, errors="coerce")
    out = pd.DataFrame(index=series.dt.floor("h"))
    # Phase 2.3.1 fix: build columns only from variables the file actually
    # carries — a scalar-None column made dropna() discard every row for the
    # t2m-only airport request.
    if "t2m" in frame:
        out["t2m_c"] = frame["t2m"].to_numpy() - 273.15
    if "d2m" in frame:
        out["dewpoint_c"] = frame["d2m"].to_numpy() - 273.15
    out = out.dropna(subset=[c for c in out.columns]).groupby(level=0).first().sort_index()
    out.attrs = {"nearest_grid_point": nearest}
    return out.astype(float)


def read_any(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return read_era5_parquet(path)
    if path.suffix in {".nc", ".nc4"}:
        return read_era5_netcdf(path)
    raise ValueError(f"unsupported ERA5 input: {path.suffix}")
