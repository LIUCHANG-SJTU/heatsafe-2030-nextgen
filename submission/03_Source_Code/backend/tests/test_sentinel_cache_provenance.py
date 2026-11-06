from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.models.sentinel2 import AdaptiveCapacityProxy, SentinelGridVegetation
from app.tools.sentinel2.cache import SentinelCache, file_checksum, stable_cache_key
from app.tools.sentinel2.provenance import SentinelSceneProvenance


def test_sentinel_cache_hit_and_stable_key(tmp_path) -> None:
    cache = SentinelCache(tmp_path)
    first = {"bbox": [120.0, 30.0, 120.1, 30.1], "asset": "B04"}
    second = {"asset": "B04", "bbox": [120.0, 30.0, 120.1, 30.1]}
    assert stable_cache_key(first) == stable_cache_key(second)
    path = cache.search_path(stable_cache_key(first))
    cache.write_json(path, {"features": []})
    assert cache.read_json(path) == {"features": []}


def test_sentinel_checksum_and_required_provenance(tmp_path) -> None:
    raw = tmp_path / "window.tif"
    raw.write_bytes(b"bounded-real-window")
    checksum = file_checksum(raw)
    assert checksum.startswith("sha256:")
    assert checksum == file_checksum(raw)
    provenance = SentinelSceneProvenance(
        collection="sentinel-2-l2a",
        scene_id="scene",
        platform="Sentinel-2C",
        acquisition_datetime=datetime(2026, 7, 31, tzinfo=UTC),
        b04_asset_key="B04",
        b08_asset_key="B08",
        scl_asset_key="SCL",
        product_metadata_asset_key="product-metadata",
        b04_scale=0.0001,
        b04_offset=-0.1,
        b08_scale=0.0001,
        b08_offset=-0.1,
        scaling_source="official product metadata",
        source_crs="EPSG:32650",
        b04_resolution=10,
        b08_resolution=10,
        scl_resolution=20,
        analysis_crs="EPSG:32651",
        analysis_resolution=10,
        scene_quality_mask_policy="exclude invalid SCL classes",
        vegetation_mask_policy="exclude water from land NDVI",
        retrieved_at=datetime.now(UTC),
        raw_artifacts={"b04_window": str(raw)},
        checksums={
            "b04_window": checksum,
            "b08_window": checksum,
            "scl_window": checksum,
            "product_metadata": checksum,
        },
    )
    assert provenance.dataset_provider == "ESA / Copernicus"
    assert provenance.access_service == "Microsoft Planetary Computer"
    assert provenance.scl_resampling_method == "nearest"


def test_sentinel_grid_model_rejects_invalid_counts() -> None:
    with pytest.raises(ValidationError, match="monotonically bounded"):
        SentinelGridVegetation(
            grid_id="HZP-0001",
            scene_id="scene",
            platform="Sentinel-2C",
            acquisition_datetime=datetime(2026, 7, 31, tzinfo=UTC),
            green_pixel_count=2,
            valid_land_pixel_count=1,
            valid_observation_pixel_count=1,
            total_analysis_pixel_count=1,
            valid_observation_fraction=1,
            valid_land_fraction=1,
            quality_flag="HIGH",
            source_id="sentinel2:test",
            adaptive_capacity=AdaptiveCapacityProxy(score=0.5),
        )


def test_insufficient_grid_cannot_publish_adaptive_score() -> None:
    with pytest.raises(ValidationError, match="INSUFFICIENT"):
        SentinelGridVegetation(
            grid_id="HZP-0001",
            scene_id="scene",
            platform="Sentinel-2C",
            acquisition_datetime=datetime(2026, 7, 31, tzinfo=UTC),
            green_pixel_count=0,
            valid_land_pixel_count=0,
            valid_observation_pixel_count=0,
            total_analysis_pixel_count=100,
            valid_observation_fraction=0,
            valid_land_fraction=0,
            quality_flag="INSUFFICIENT",
            source_id="sentinel2:test",
            adaptive_capacity=AdaptiveCapacityProxy(score=0.5),
        )
