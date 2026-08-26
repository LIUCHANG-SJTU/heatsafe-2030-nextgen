from datetime import UTC, datetime

from app.tools.landsat.cache import LandsatCache, file_checksum, stable_cache_key
from app.tools.landsat.provenance import LandsatSceneProvenance


def test_landsat_cache_and_stable_key(tmp_path) -> None:
    cache = LandsatCache(tmp_path / "cache")
    payload = {"bbox": [1, 2, 3, 4], "scene": "test"}
    path = cache.json_path("test.json")
    cache.write_json(path, payload)
    assert cache.read_json(path) == payload
    assert stable_cache_key(payload) == stable_cache_key({"scene": "test", "bbox": [1, 2, 3, 4]})
    assert file_checksum(path).startswith("sha256:")


def test_landsat_provenance_requires_real_source_fields(tmp_path) -> None:
    raw = tmp_path / "raw.tif"
    raw.write_bytes(b"real cached test bytes")
    provenance = LandsatSceneProvenance(
        collection="landsat-c2-l2",
        scene_id="scene",
        product_id="product",
        platform="landsat-9",
        acquisition_datetime=datetime(2026, 7, 1, tzinfo=UTC),
        stac_item_url="https://example.test/item",
        st_asset_key="lwir11",
        qa_asset_key="qa_pixel",
        st_qa_asset_key="qa",
        source_geometry={"type": "Polygon", "coordinates": []},
        pilot_bbox=(120.0, 30.0, 120.1, 30.1),
        source_crs="EPSG:32650",
        source_resolution=(30, 30),
        scale=0.00341802,
        offset=149.0,
        nodata=0,
        qa_mask_policy="exclude bits 0-5",
        aggregation_method="pixel-center polygon mask",
        retrieved_at=datetime.now(UTC),
        raw_artifacts={"st": str(raw)},
        checksums={"st": file_checksum(raw)},
    )
    assert provenance.dataset_provider == "U.S. Geological Survey"
    assert provenance.access_service == "Microsoft Planetary Computer"
    assert provenance.water_mask_policy == "KEEP"

