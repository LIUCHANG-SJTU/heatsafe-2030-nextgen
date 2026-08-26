import numpy as np

from app.risk.normalize import require_complete, robust_normalize


def test_robust_normalization_clips_outliers() -> None:
    result = robust_normalize([0, 1, 2, 3, 1000])
    assert np.nanmin(result) == 0
    assert np.nanmax(result) == 1
    assert 0 < result[2] < 1


def test_constant_values_are_neutral() -> None:
    result = robust_normalize([4, 4, 4])
    assert result.tolist() == [0.5, 0.5, 0.5]


def test_missing_values_remain_missing() -> None:
    result = robust_normalize([1, np.nan, 3])
    assert np.isnan(result[1])
    assert require_complete(result).tolist() == [True, False, True]

