from app.tools.landsat.stac import (
    asset_band_metadata,
    candidate_from_item,
    discover_asset_keys,
)


def sample_item() -> dict:
    return {
        "id": "LC09_L2SP_119039_20260731_02_T1",
        "properties": {
            "datetime": "2026-07-31T02:30:45Z",
            "platform": "landsat-9",
            "eo:cloud_cover": 12.5,
        },
        "assets": {
            "lwir11": {
                "href": "https://example.test/LC09_L2SP_119039_20260731_20260801_02_T1_ST_B10.TIF",
                "title": "Surface Temperature Band",
                "roles": ["data", "temperature"],
                "raster:bands": [
                    {"scale": 0.00341802, "offset": 149.0, "nodata": 0}
                ],
            },
            "qa_pixel": {
                "href": "https://example.test/QA_PIXEL.TIF",
                "title": "Pixel Quality Assessment Band",
            },
            "qa": {
                "href": "https://example.test/ST_QA.TIF",
                "title": "Surface Temperature Quality Assessment Band",
            },
        },
    }


def test_landsat_asset_discovery_uses_metadata() -> None:
    item = sample_item()
    assert discover_asset_keys(item) == {
        "st": "lwir11",
        "qa_pixel": "qa_pixel",
        "st_qa": "qa",
    }
    assert asset_band_metadata(item, "lwir11")["scale"] == 0.00341802


def test_landsat_item_parsing_retains_product_identity() -> None:
    candidate = candidate_from_item(sample_item())
    assert candidate.scene_id == "LC09_L2SP_119039_20260731_02_T1"
    assert candidate.product_id == "LC09_L2SP_119039_20260731_20260801_02_T1"
    assert candidate.platform == "landsat-9"
    assert candidate.st_asset_available
    assert candidate.qa_asset_available

