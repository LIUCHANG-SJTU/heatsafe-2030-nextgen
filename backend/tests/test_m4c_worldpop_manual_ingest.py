from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

from app.tools.worldpop.manual_ingest import (
    WORLDPOP_MANUAL_RASTER_SPECS,
    validate_manual_worldpop_files,
)


AOI_BBOX = (120.11897145, 30.23352859, 120.17094993, 30.27865241)


def test_m4c_manual_manifest_matches_official_asset_contract() -> None:
    assert len(WORLDPOP_MANUAL_RASTER_SPECS) == 11
    assert [spec.age_code for spec in WORLDPOP_MANUAL_RASTER_SPECS] == [
        None,
        "00",
        "01",
        "05",
        "10",
        "65",
        "70",
        "75",
        "80",
        "85",
        "90",
    ]
    assert WORLDPOP_MANUAL_RASTER_SPECS[0].filename == (
        "chn_pop_2026_CN_100m_R2025A_v1.tif"
    )
    assert all(
        spec.filename == f"chn_t_{spec.age_code}_2026_CN_100m_R2025A_v1.tif"
        for spec in WORLDPOP_MANUAL_RASTER_SPECS[1:]
    )


def test_m4c_missing_manual_files_is_waiting_not_failure(tmp_path: Path) -> None:
    result = validate_manual_worldpop_files(tmp_path, AOI_BBOX)

    assert result["m4c_status"] == "WAITING_FOR_MANUAL_WORLDPOP_FILES"
    assert result["required_file_count"] == 11
    assert result["present_file_count"] == 0
    assert result["valid_file_count"] == 0
    assert len(result["missing_files"]) == 11
    assert result["network_downloads"] == 0
    assert result["ready_for_local_raster_processing"] is False


def test_m4c_local_manual_rasters_validate_without_full_array_read(
    tmp_path: Path,
) -> None:
    transform = from_origin(120.10, 30.30, 1 / 1200, 1 / 1200)
    data = np.ones((100, 100), dtype="float32")
    for spec in WORLDPOP_MANUAL_RASTER_SPECS:
        with rasterio.open(
            tmp_path / spec.filename,
            "w",
            driver="GTiff",
            width=100,
            height=100,
            count=1,
            dtype="float32",
            crs="EPSG:4326",
            transform=transform,
            nodata=-99999.0,
        ) as target:
            target.write(data, 1)

    result = validate_manual_worldpop_files(tmp_path, AOI_BBOX)

    assert result["m4c_status"] == "READY_FOR_LOCAL_RASTER_PROCESSING"
    assert result["manual_worldpop_ingest"] == "PASS"
    assert result["present_file_count"] == 11
    assert result["valid_file_count"] == 11
    assert result["missing_files"] == []
    assert result["invalid_files"] == []
    assert result["worldpop_backend"] == "LOCAL_MANUAL_RASTER"
    assert result["ready_for_local_raster_processing"] is True
    assert all(item["sha256"] for item in result["files"])
    sample_pixel_counts = [
        np.prod(item["geotiff"]["aoi_test_window_shape"])
        for item in result["files"]
    ]
    assert all(0 < count <= 20_000 for count in sample_pixel_counts)
