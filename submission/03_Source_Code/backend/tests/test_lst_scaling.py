import numpy as np

from app.tools.landsat.temperature import (
    OFFICIAL_OFFSET_K,
    OFFICIAL_SCALE,
    scale_surface_temperature,
    valid_temperature_mask,
)


def test_lst_scaling_kelvin_and_celsius() -> None:
    dn = np.array([10000], dtype=np.uint16)
    celsius = scale_surface_temperature(dn)
    expected_kelvin = 10000 * OFFICIAL_SCALE + OFFICIAL_OFFSET_K
    assert np.isclose(celsius[0] + 273.15, expected_kelvin)
    assert np.isclose(celsius[0], expected_kelvin - 273.15)


def test_lst_nodata_and_nonfinite_are_invalid() -> None:
    dn = np.array([0.0, 20000.0, np.nan])
    qa = np.array([True, True, True])
    assert valid_temperature_mask(dn, qa, nodata=0).tolist() == [False, True, False]

