from __future__ import annotations

from pathlib import Path

import pytest

from app.action.catalog import ACTION_FAMILY_STABLE_ORDER
from app.action.models import ActionFamily, GridActionPlan, HotspotActionOverview
from app.action.service import ActionRecommendationService
from app.agent.query_service import HeatSafeQueryService
from app.services.demo_repository import DemoRepository


PROJECT = Path(__file__).resolve().parents[2]
REPOSITORY = DemoRepository(PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json")


def service() -> ActionRecommendationService:
    return ActionRecommendationService(HeatSafeQueryService(REPOSITORY))


def test_priorities_exactly_follow_existing_contribution_points() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    grid = REPOSITORY.get_grid(grid_id)
    result = service().recommend_for_grid(grid_id, limit=4)
    plan = GridActionPlan.model_validate(result.data)
    expected = sorted(
        [
            (ActionFamily.HEAT_EXPOSURE_MITIGATION, grid["hazard_contribution_points"]),
            (ActionFamily.POPULATION_EXPOSURE_MANAGEMENT, grid["exposure_contribution_points"]),
            (ActionFamily.VULNERABLE_POPULATION_PROTECTION, grid["vulnerability_contribution_points"]),
            (ActionFamily.ADAPTIVE_CAPACITY_ENHANCEMENT, grid["adaptive_deficit_contribution_points"]),
        ],
        key=lambda item: (-float(item[1]), ACTION_FAMILY_STABLE_ORDER[item[0]]),
    )
    assert [(card.action_family, card.signal_points) for card in plan.action_cards] == expected


def test_priority_ties_use_stable_family_order() -> None:
    ranked = service().rank_signals({family: 10.0 for family in ActionFamily})
    assert [family for family, _ in ranked] == sorted(ActionFamily, key=ACTION_FAMILY_STABLE_ORDER.__getitem__)


def test_only_top_n_cards_are_returned() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    plan = GridActionPlan.model_validate(service().recommend_for_grid(grid_id, limit=2).data)
    assert [card.priority_rank for card in plan.action_cards] == [1, 2]


def test_underlying_contribution_values_are_copied_exactly() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    grid = REPOSITORY.get_grid(grid_id)
    result = service().recommend_for_grid(grid_id, limit=4)
    signal_facts = [item for item in result.evidence if item.metric == "action_signal_points"]
    expected = {
        grid["hazard_contribution_points"],
        grid["exposure_contribution_points"],
        grid["vulnerability_contribution_points"],
        grid["adaptive_deficit_contribution_points"],
    }
    assert {item.value for item in signal_facts} == expected


def test_water_grid_does_not_receive_normal_action_plan() -> None:
    water = next(grid for grid in REPOSITORY.iter_grids() if grid["analysis_status"] == "NON_URBAN_WATER")
    with pytest.raises(ValueError, match="ACTION_PLAN_UNAVAILABLE_NON_URBAN_WATER"):
        service().recommend_for_grid(water["grid_id"])


def test_no_future_effect_estimate_is_emitted() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    plan = GridActionPlan.model_validate(service().recommend_for_grid(grid_id).data)
    assert all(card.effect_estimate is None for card in plan.action_cards)
    assert "predicted_risk_after" not in plan.model_dump()
    assert "benefit_percent" not in plan.model_dump()


def test_hotspot_overview_is_deterministic_and_not_budget_optimization() -> None:
    overview = HotspotActionOverview.model_validate(service().recommend_for_hotspots(limit=5).data)
    assert len(overview.items) == 5
    assert [item.hotspot_rank for item in overview.items] == [1, 2, 3, 4, 5]
    assert all(item.effect_estimate is None for item in overview.items)
    assert "budget" not in overview.model_dump_json().lower()
