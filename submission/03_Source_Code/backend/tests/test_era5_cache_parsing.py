from pathlib import Path
import zipfile

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from app.tools.era5.cache import ERA5Cache, file_checksum, request_hash
from app.tools.era5.contract import DATASET_ID, request_for
from app.tools.era5.parsing import parse_era5_point


def test_era5_request_hash_and_cache_are_stable(tmp_path: Path) -> None:
    first = request_for("2026-07-31/2026-07-31")
    second = {key: first[key] for key in reversed(first)}
    assert request_hash(DATASET_ID, first) == request_hash(DATASET_ID, second)
    cache = ERA5Cache(tmp_path)
    cache.write_json(cache.request_path("a" * 64), first)
    assert cache.request_path("a" * 64).exists()


def test_parse_realistic_era5_point_netcdf(tmp_path: Path) -> None:
    times = pd.date_range("2026-07-31", periods=3, freq="h")
    dataset = xr.Dataset(
        data_vars={
            "t2m": ("valid_time", np.array([300.0, 301.0, 302.0]), {"units": "K"}),
            "d2m": ("valid_time", np.array([295.0, 296.0, 297.0]), {"units": "K"}),
        },
        coords={
            "valid_time": times,
            "latitude": 30.2,
            "longitude": 120.1,
        },
    )
    path = tmp_path / "point.nc"
    dataset.to_netcdf(path, engine="h5netcdf")
    parsed = parse_era5_point(path)
    assert parsed.latitude == pytest.approx(30.2)
    assert parsed.longitude == pytest.approx(120.1)
    assert parsed.frame.iloc[0]["air_temperature_c"] == pytest.approx(26.85)
    assert file_checksum(path).startswith("sha256:")

    archive = tmp_path / "response.nc"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.write(path, arcname="era5-point.nc")
    zipped_parsed = parse_era5_point(archive)
    assert len(zipped_parsed.frame) == 3
