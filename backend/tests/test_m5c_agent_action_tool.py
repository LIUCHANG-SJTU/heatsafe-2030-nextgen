from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.providers.base import ProviderTurn, ToolChoiceMode
from app.agent.providers.mock import MockProvider
from app.agent.query_service import HeatSafeQueryService
from app.agent.schemas import AgentQueryRequest
from app.agent.tool_capabilities import ToolEvidenceCapabilities
from app.agent.tools.contracts import RecommendActionsInput, provider_tool_schemas, tool_names
from app.agent.tools.registry import ToolRegistry
from app.services.demo_repository import DemoRepository


PROJECT = Path(__file__).resolve().parents[2]
REPOSITORY = DemoRepository(PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json")


def service() -> HeatSafeQueryService:
    return HeatSafeQueryService(REPOSITORY)


def test_status_reports_exactly_nine_public_tools() -> None:
    # Phase 2.0: get_data_times joins the public toolset (temporal inventory,
    # read-only). Contract change is explicit: 8 -> 9.
    names = tool_names()
    assert len(names) == 9
    assert names[-1] == "get_data_times"
    assert names[-2] == "recommend_actions"
    assert [item["function"]["name"] for item in provider_tool_schemas()] == names


def test_recommend_actions_validates_grid_and_hotspot_scopes() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    assert RecommendActionsInput(scope="selected_grid", grid_id=grid_id, limit=3).grid_id == grid_id
    assert RecommendActionsInput(scope="hotspots", limit=5).grid_id is None
    with pytest.raises(ValidationError):
        RecommendActionsInput(scope="grid", limit=3)
    with pytest.raises(ValidationError):
        RecommendActionsInput(scope="hotspots", grid_id=grid_id, limit=5)


def test_recommend_actions_result_emits_required_action_evidence() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    result = ToolRegistry(service()).execute("recommend_actions", {
        "scope": "grid",
        "grid_id": grid_id,
        "limit": 3,
    })
    metrics = {item.metric for item in result.evidence}
    assert {
        "action_priority_rank",
        "action_family",
        "action_signal_metric",
        "action_signal_points",
        "action_catalog_version",
        "recommendation_status",
        "action_guidance_ref",
    } <= metrics
    assert ToolEvidenceCapabilities().tools_covering_all([
        "action_priority_rank",
        "action_family",
        "action_signal_points",
        "recommendation_status",
    ]) == ["recommend_actions"]


def test_recommend_actions_wrong_or_missing_grid_fails_closed() -> None:
    registry = ToolRegistry(service())
    with pytest.raises((ValidationError, ValueError)):
        registry.execute("recommend_actions", {"scope": "selected_grid", "limit": 3})
    with pytest.raises(KeyError):
        registry.execute("recommend_actions", {"scope": "grid", "grid_id": "NOT-A-GRID", "limit": 3})


@pytest.mark.anyio
async def test_provider_selects_recommend_actions_without_named_forcing() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]

    def scripted(messages, tools, metadata):
        assert metadata["tool_choice_mode"] == ToolChoiceMode.AUTO
        assert "tool_choice" not in metadata
        assert {item["function"]["name"] for item in tools} == set(tool_names())
        return ProviderTurn(tool_calls=[{
            "id": "action-plan",
            "name": "recommend_actions",
            "arguments": {"scope": "selected_grid", "limit": 3},
        }])

    response = await GroundedAgent(service(), provider=MockProvider(scripted)).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "这个区域应该优先做什么？"}],
        context={"selected_grid_id": grid_id},
    ))
    assert response.tool_trace[0].tool_name == "recommend_actions"
    assert response.qualification.semantic_intent == "GRID_ACTION_RECOMMENDATION"
    assert response.qualification.semantic_contract_status == "PASS"
    assert response.validation.status == "PASS"
    assert response.qualification.fallback_used is False
