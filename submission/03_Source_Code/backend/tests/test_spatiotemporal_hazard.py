import numpy as np

from app.risk.hazard import spatiotemporal_hazard
from app.risk.spatial_heat import spatial_heat_scores


def test_spatial_heat_ties_and_constant_array() -> None:
    assert np.allclose(spatial_heat_scores(np.array([4, 4, 4])), 0.5)
    scores = spatial_heat_scores(np.array([1, 2, 2, 4]))
    assert scores[1] == scores[2]
    assert scores[0] == 0
    assert scores[-1] == 1


def test_hazard_formula_and_shared_context_rank_invariance() -> None:
    spatial = np.array([0.1, 0.4, 0.9])
    orders = []
    for weight in (0.6, 0.7, 0.8):
        hazard = spatiotemporal_hazard(spatial, 0.75, weight)
        orders.append(np.argsort(hazard).tolist())
    assert orders == [[0, 1, 2]] * 3
    assert spatiotemporal_hazard(np.array([0]), 0, 0.7)[0] == 0
    assert spatiotemporal_hazard(np.array([1]), 1, 0.7)[0] == 1
