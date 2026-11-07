from __future__ import annotations

from pathlib import Path

from app.action.service import ActionRecommendationService
from app.agent.query_service import HeatSafeQueryService
from app.agent.schemas import CompareGridsInput, FilterOperator, GridFilter, MethodologyTopic, QueryGridsInput
from app.agent.tool_capabilities import ToolEvidenceCapabilities
from app.agent.tools.contracts import tool_names
from app.services.demo_repository import DemoRepository


PROJECT = Path(__file__).resolve().parents[2]
REPOSITORY = DemoRepository(PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json")


def service() -> HeatSafeQueryService:
    return HeatSafeQueryService(REPOSITORY)


def test_tool_evidence_capability_registry_matches_tool_results() -> None:
    query_service = service()
    ids = [row["grid_id"] for row in query_service.hotspots(2).data]
    representative = {
        "get_demo_summary": query_service.summary(),
        "inspect_grid": query_service.inspect(ids[0]),
        "list_hotspots": query_service.hotspots(2),
        "compare_grids": query_service.compare(CompareGridsInput(grid_ids=ids)),
        "query_grids": query_service.query(QueryGridsInput(
            filters=[GridFilter(field="population_total", op=FilterOperator.GT, value=0)],
            limit=2,
        )),
        "explain_risk": query_service.explain(ids[0]),
        "get_methodology": query_service.methodology(MethodologyTopic.WATER_RULE),
        "recommend_actions": ActionRecommendationService(query_service).recommend_for_grid(ids[0]),
            "get_data_times": query_service.data_times(),
    }
    registry = ToolEvidenceCapabilities()
    assert list(registry.tool_names) == tool_names()
    for tool_name, result in representative.items():
        emitted = {item.metric for item in result.evidence}
        capability = registry.for_tool(tool_name)
        assert emitted <= capability.may_provide
        assert capability.always_provides <= emitted


def test_completion_filters_tools_by_missing_evidence() -> None:
    registry = ToolEvidenceCapabilities()
    assert registry.tools_covering_all(["risk_scope"]) == ["get_demo_summary"]
    assert registry.tools_covering_all(["analysis_status", "water_fraction_grid"]) == [
        "inspect_grid",
        "explain_risk",
    ]


def test_completion_excludes_incapable_public_tools() -> None:
    candidates = ToolEvidenceCapabilities().tools_covering_all(["risk_scope"])
    assert "get_methodology" not in candidates
    assert "inspect_grid" not in candidates


def test_completion_candidate_set_not_case_id_driven() -> None:
    registry = ToolEvidenceCapabilities()
    expected = registry.tools_covering_all(["risk_scope"])
    assert expected == registry.tools_covering_all(tuple(["risk_scope"]))
    assert all("summary-02" not in tool_name for tool_name in registry.tool_names)


def test_multi_slot_completion_requires_single_tool_cover_all_slots() -> None:
    registry = ToolEvidenceCapabilities()
    assert registry.tools_covering_all([
        "analysis_status",
        "water_fraction_grid",
        "water_exclusion_policy",
    ]) == []


def test_conditional_capability_not_treated_as_unconditional() -> None:
    registry = ToolEvidenceCapabilities()
    methodology = registry.for_tool("get_methodology")
    explain = registry.for_tool("explain_risk")
    assert "water_exclusion_policy" in methodology.conditionally_provides
    assert "water_exclusion_policy" not in methodology.always_provides
    assert "dominant_weighted_contribution" in explain.conditionally_provides
    assert "dominant_weighted_contribution" not in explain.always_provides
    hotspots = registry.for_tool("list_hotspots")
    assert "dominant_weighted_contribution" in hotspots.conditionally_provides
    assert "dominant_weighted_contribution" not in hotspots.always_provides


def test_required_any_slot_is_covered_by_either_alternative() -> None:
    registry = ToolEvidenceCapabilities()
    assert registry.tools_covering_all([
        "green_fraction_land",
        "one_of:elderly_share|child_share",
    ]) == ["inspect_grid", "explain_risk"]


def test_no_capable_tool_returns_empty_candidate_set() -> None:
    assert ToolEvidenceCapabilities().tools_covering_all(["unknown_evidence_slot"]) == []
