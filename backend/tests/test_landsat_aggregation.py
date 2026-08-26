import numpy as np
from affine import Affine

from app.tools.landsat.aggregate import aggregate_temperature
from app.tools.landsat.raster import geometry_pixel_mask


def test_grid_raster_overlap_uses_polygon_mask() -> None:
    transform = Affine.translation(0, 300) * Affine.scale(30, -30)
    polygon = {
        "type": "Polygon",
        "coordinates": [[[0, 0], [0, 300], [150, 300], [150, 0], [0, 0]]],
    }
    mask = geometry_pixel_mask(
        polygon, "EPSG:3857", transform, (10, 10), source_crs="EPSG:3857"
    )
    assert mask.sum() == 50


def test_grid_lst_statistics_and_valid_fraction() -> None:
    values = np.arange(1, 11, dtype=float)
    inside = np.ones(10, dtype=bool)
    valid = np.array([True] * 8 + [False] * 2)
    stats = aggregate_temperature(values, inside, valid)
    assert stats["valid_pixel_fraction"] == 0.8
    assert stats["quality_flag"] == "HIGH"
    assert stats["lst_mean_c"] == 4.5
    assert stats["lst_median_c"] == 4.5
    assert stats["land_surface_temperature_c"] == 4.5
    assert np.isclose(stats["lst_p90_c"], 7.3)


def test_insufficient_coverage_suppresses_statistics() -> None:
    values = np.arange(10, dtype=float)
    inside = np.ones(10, dtype=bool)
    valid = np.array([True] + [False] * 9)
    stats = aggregate_temperature(values, inside, valid)
    assert stats["quality_flag"] == "INSUFFICIENT"
    assert stats["lst_median_c"] is None
    assert stats["land_surface_temperature_c"] is None
