import numpy as np
import pytest

from app.tools.sentinel2.aggregation import aggregate_vegetation


def test_water_dominated_grid_has_distinct_green_fractions() -> None:
    ndvi = np.array([0.8, 0.7] + [np.nan] * 8)
    observation = np.ones(10, dtype=bool)
    land = np.array([True, True] + [False] * 8)
    result = aggregate_vegetation(
        ndvi,
        inside_grid=np.ones(10, dtype=bool),
        observation_valid=observation,
        valid_land=land,
        threshold=0.3,
    )
    assert result["green_fraction_land"] == pytest.approx(1.0)
    assert result["green_fraction_grid"] == pytest.approx(0.2)
    assert result["green_pixel_count"] == 2
    assert result["valid_land_pixel_count"] == 2
    assert result["valid_observation_pixel_count"] == 10


def test_landless_grid_does_not_divide_by_zero() -> None:
    result = aggregate_vegetation(
        np.full(4, np.nan),
        inside_grid=np.ones(4, dtype=bool),
        observation_valid=np.ones(4, dtype=bool),
        valid_land=np.zeros(4, dtype=bool),
        threshold=0.3,
    )
    assert result["green_fraction_land"] is None
    assert result["ndvi_median"] is None

