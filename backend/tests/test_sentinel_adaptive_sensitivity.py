import numpy as np

from app.tools.sentinel2.adaptive import percentile_rank
from app.tools.sentinel2.sensitivity import threshold_sensitivity


def test_adaptive_capacity_percentile_is_bounded_and_deterministic() -> None:
    result = percentile_rank(np.array([0.1, 0.2, 0.2, 0.9]))
    assert np.all((0 <= result) & (result <= 1))
    assert result[1] == result[2]
    assert result[0] == 0
    assert result[-1] == 1


def test_tied_maxima_receive_full_percentile_rank() -> None:
    result = percentile_rank(np.array([0.1, 0.5, 1.0, 1.0]))
    assert result[-1] == result[-2] == 1.0


def test_green_threshold_sensitivity_reports_rank_and_top_overlap() -> None:
    grids = [
        np.array([0.1, 0.25, 0.35, 0.5]),
        np.array([0.15, 0.3, 0.45, 0.6]),
        np.array([0.2, 0.4, 0.5, 0.7]),
    ]
    report = threshold_sensitivity(grids, thresholds=[0.2, 0.3, 0.4], top_n=2)
    assert report["formal_threshold"] == 0.3
    assert set(report["comparisons"]) == {"0.20", "0.30", "0.40"}
    assert report["comparisons"]["0.30"]["spearman_correlation"] == 1.0
    assert report["comparisons"]["0.30"]["top_n_overlap"] == 1.0
