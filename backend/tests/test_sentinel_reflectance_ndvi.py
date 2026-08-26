import numpy as np
import pytest

from app.tools.sentinel2.ndvi import calculate_ndvi
from app.tools.sentinel2.scaling import dn_to_reflectance
from app.tools.sentinel2.assets import discover_asset_keys


def test_reflectance_scaling_with_offset() -> None:
    result = dn_to_reflectance(
        np.array([1000.0]), scale=0.0001, offset=-0.1, nodata=None
    )
    assert result[0] == pytest.approx(0.0)


def test_reflectance_scaling_handles_nodata_and_nan() -> None:
    values = np.array([0.0, 2000.0, np.nan])
    result = dn_to_reflectance(values, 0.0001, -0.1, nodata=0)
    assert np.isnan(result[0])
    assert result[1] == pytest.approx(0.1)
    assert np.isnan(result[2])


def test_ndvi_positive_neutral_negative_and_zero_denominator() -> None:
    red = np.array([0.1, 0.2, 0.3, 0.0, np.nan])
    nir = np.array([0.5, 0.2, 0.1, 0.0, 0.4])
    result = calculate_ndvi(red, nir)
    assert result[0] == pytest.approx(2 / 3)
    assert result[1] == pytest.approx(0)
    assert result[2] == pytest.approx(-0.5)
    assert np.isnan(result[3])
    assert np.isnan(result[4])
    assert not np.isinf(result).any()


def test_asset_discovery_prefers_physical_band_over_visual_preview() -> None:
    item = {
        "assets": {
            "B04": {"eo:bands": [{"name": "B04", "common_name": "red"}]},
            "B08": {"eo:bands": [{"name": "B08", "common_name": "nir"}]},
            "visual": {
                "eo:bands": [
                    {"name": "B04", "common_name": "red"},
                    {"name": "B03", "common_name": "green"},
                    {"name": "B02", "common_name": "blue"},
                ]
            },
            "SCL": {"title": "Scene classification map (SCL)"},
            "product-metadata": {"title": "Product metadata"},
        }
    }
    assert discover_asset_keys(item) == {
        "b04": "B04",
        "b08": "B08",
        "scl": "SCL",
        "product_metadata": "product-metadata",
    }
