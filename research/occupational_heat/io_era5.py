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
    # newer CDS files concat expver (ERA5T); take the first valid slice
    if "expver" in dataset.dims:
        dataset = dataset.isel(expver=0, drop=True)
    # Select the grid point NEAREST the GHCNh XIAOSHAN station — an area box
    # returns multiple cells and averaging them would invent a hybrid series.
    station_lat, station_lon = 30.228333, 120.431667
    dataset = dataset.sel(latitude=station_lat, longitude=station_lon, method="nearest")
    nearest = {"latitude": float(dataset.latitude), "longitude": float(dataset.longitude)}
    frame = dataset.to_dataframe()
    time_key = "valid_time" if "valid_time" in frame.index.names else "time"
    frame = frame.reset_index()
    series = pd.to_datetime(frame[time_key], utc=True, errors="coerce")
    out = pd.DataFrame({
        "t2m_c": (frame["t2m"].to_numpy() - 273.15) if "t2m" in frame else None,
        "dewpoint_c": (frame["d2m"].to_numpy() - 273.15) if "d2m" in frame else None,
    }, index=series.dt.floor("h"))
    out = out.dropna().groupby(level=0).first().sort_index()
    out.attrs = {"nearest_grid_point": nearest}
    return out.astype(float)


def read_any(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return read_era5_parquet(path)
    if path.suffix in {".nc", ".nc4"}:
        return read_era5_netcdf(path)
    raise ValueError(f"unsupported ERA5 input: {path.suffix}")
