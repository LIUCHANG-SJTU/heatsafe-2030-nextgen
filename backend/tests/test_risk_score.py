import math

import pytest

from app.fixtures.pipeline import build_fixture_cells
from app.risk.score import DEFAULT_WEIGHTS, RiskEngine, RiskWeights


def test_risk_scores_and_components_are_bounded() -> None:
    scored = RiskEngine().score(build_fixture_cells())
    assert len(scored) == 100
    for cell in scored:
        assert 0 <= cell.risk_score <= 100
        assert 0 <= cell.hazard_score <= 1
        assert 0 <= cell.exposure_score <= 1
        assert 0 <= cell.vulnerability_score <= 1
        assert 0 <= cell.adaptive_capacity_score <= 1
        expected = 100 * (
            DEFAULT_WEIGHTS.hazard * cell.hazard_score
            + DEFAULT_WEIGHTS.exposure * cell.exposure_score
            + DEFAULT_WEIGHTS.vulnerability * cell.vulnerability_score
            + DEFAULT_WEIGHTS.adaptive_capacity_gap
            * (1 - cell.adaptive_capacity_score)
        )
        assert cell.risk_score == pytest.approx(expected, abs=0.001)


def test_hotter_scenario_does_not_reduce_hazard() -> None:
    cells = build_fixture_cells()
    current = RiskEngine().score(cells, temperature_delta=0)
    hotter = RiskEngine().score(cells, temperature_delta=2)
    assert all(
        future.hazard_score >= baseline.hazard_score
        for baseline, future in zip(current, hotter, strict=True)
    )
    assert sum(cell.risk_score for cell in hotter) > sum(
        cell.risk_score for cell in current
    )


def test_missing_required_value_fails_closed() -> None:
    cells = build_fixture_cells()
    cells[0].ndvi = math.nan
    with pytest.raises(ValueError, match="HZ-FIX-00001"):
        RiskEngine().score(cells)


def test_invalid_weights_are_rejected() -> None:
    with pytest.raises(ValueError, match="sum to 1.0"):
        RiskWeights(0.5, 0.25, 0.20, 0.15)


def test_temperature_delta_is_bounded() -> None:
    with pytest.raises(ValueError, match="between 0 and 5"):
        RiskEngine().score(build_fixture_cells(), temperature_delta=6)

