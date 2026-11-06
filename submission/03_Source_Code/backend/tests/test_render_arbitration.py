from __future__ import annotations

from pathlib import Path

import pytest

from app.agent.evidence import ToolResult, fact
from app.agent.evidence_ledger import EvidenceLedger
from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.providers.base import ProviderTurn, ToolChoiceMode
from app.agent.providers.mock import MockProvider
from app.agent.query_service import HeatSafeQueryService
from app.agent.render_arbitration import (
    SEMANTIC_RENDER_NO_SINGLE_RESULT_COVERS_CONTRACT,
    SemanticRenderArbitrationError,
    SemanticRenderArbitrator,
)
from app.agent.renderer import DeterministicGroundedRenderer
from app.agent.schemas import AgentQueryRequest
from app.agent.semantic_contract import SemanticIntentContract, SemanticRequirement
from app.services.demo_repository import DemoRepository


PROJECT = Path(__file__).resolve().parents[2]
REPOSITORY = DemoRepository(PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json")


def service() -> HeatSafeQueryService:
    return HeatSafeQueryService(REPOSITORY)


def arbitrator() -> SemanticRenderArbitrator:
    return SemanticRenderArbitrator(DeterministicGroundedRenderer(), SemanticIntentContract())


def hotspot_requirement() -> SemanticRequirement:
    return SemanticIntentContract().identify("这些热点由哪项加权贡献主导？")


def assigned_results() -> tuple[ToolResult, ToolResult]:
    ledger = EvidenceLedger()
    return ledger.append(service().hotspots(3)), ledger.append(service().summary())


def test_semantic_render_arbitrator_prefers_full_contract_result() -> None:
    hotspots, summary = assigned_results()
    decision = arbitrator().select([hotspots, summary], hotspot_requirement(), "这些热点由哪项贡献主导？")
    assert decision is not None
    assert decision.selected_result is hotspots
    assert decision.full_contract_candidates == ("list_hotspots",)
    assert decision.selection_reason == "SEMANTIC_CONTRACT_FULL_COVERAGE"


def test_semantic_render_arbitration_is_order_independent() -> None:
    hotspots, summary = assigned_results()
    forward = arbitrator().select([hotspots, summary], hotspot_requirement(), "热点的最大贡献项？")
    reverse = arbitrator().select([summary, hotspots], hotspot_requirement(), "热点的最大贡献项？")
    assert forward is not None and reverse is not None
    assert forward.selected_result.tool_name == reverse.selected_result.tool_name == "list_hotspots"


def test_summary_result_does_not_borrow_hotspot_evidence_for_arbitration() -> None:
    hotspots, summary = assigned_results()
    decision = arbitrator().select([hotspots, summary], hotspot_requirement(), "热点由哪项贡献主导？")
    assert decision is not None
    coverage = {item["tool_name"]: item for item in decision.candidate_coverage}
    assert coverage["list_hotspots"]["full_contract"] is True
    assert coverage["get_demo_summary"]["full_contract"] is False
    assert coverage["get_demo_summary"]["covered_requirements"] == 0


def test_grid_binding_participates_in_render_arbitration() -> None:
    hotspots, summary = assigned_results()
    unrelated = hotspots.model_copy(update={
        "evidence": [
            item.model_copy(update={"grid_id": "UNRELATED-GRID"})
            if item.metric == "dominant_weighted_contribution"
            else item
            for item in hotspots.evidence
        ],
    })
    decision = arbitrator().select([unrelated, summary], hotspot_requirement(), "热点由哪项贡献主导？")
    assert decision is not None
    hotspot_coverage = decision.candidate_coverage[0]
    assert hotspot_coverage["full_contract"] is False
    assert hotspot_coverage["binding_specificity"] == 0
    assert hotspot_coverage["missing_slots"] == ["binding:hotspot_rank_to_dominant_weighted_contribution"]


def test_partial_result_not_selected_when_full_result_exists() -> None:
    hotspots, _ = assigned_results()
    partial = hotspots.model_copy(update={
        "evidence": [item for item in hotspots.evidence if item.metric != "dominant_weighted_contribution"],
    })
    decision = arbitrator().select([partial, hotspots], hotspot_requirement(), "热点贡献项？")
    assert decision is not None
    assert decision.selected_result is hotspots
    assert decision.candidate_coverage[0]["full_contract"] is False
    assert decision.candidate_coverage[1]["full_contract"] is True


def test_no_single_result_covering_contract_fails_closed() -> None:
    rank_only = ToolResult(
        tool_name="list_hotspots",
        data=[],
        evidence=[fact("hotspot_rank", "rank", 1, grid_id="GRID-A", source_component="RISK_MODEL")],
        result_count=1,
    )
    dominant_only = ToolResult(
        tool_name="get_demo_summary",
        data={},
        evidence=[fact("dominant_weighted_contribution", "dominant", "hazard", grid_id="GRID-A", source_component="RISK_MODEL")],
        result_count=1,
    )
    with pytest.raises(SemanticRenderArbitrationError, match=SEMANTIC_RENDER_NO_SINGLE_RESULT_COVERS_CONTRACT):
        arbitrator().select([rank_only, dominant_only], hotspot_requirement(), "热点贡献项？")


def test_single_renderable_result_preserves_existing_behavior() -> None:
    _, summary = assigned_results()
    decision = arbitrator().select([summary], hotspot_requirement(), "热点贡献项？")
    assert decision is not None
    assert decision.selected_result is summary
    assert decision.selection_reason == "SINGLE_RENDERABLE_RESULT"
    assert decision.used is False


def test_no_active_contract_preserves_normal_behavior() -> None:
    hotspots, summary = assigned_results()
    decision = arbitrator().select([hotspots, summary], SemanticRequirement("UNCONSTRAINED"), "给我一些信息")
    assert decision is not None
    assert decision.selected_result is summary
    assert decision.selection_reason == "NO_ACTIVE_SEMANTIC_CONTRACT"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "tool_order",
    [
        ("list_hotspots", "get_demo_summary"),
        ("get_demo_summary", "list_hotspots"),
    ],
)
async def test_hotspot_driver_same_turn_multi_tool_selects_hotspot_result(tool_order: tuple[str, str]) -> None:
    calls = {
        "list_hotspots": {"id": "hotspots", "name": "list_hotspots", "arguments": {"limit": 3}},
        "get_demo_summary": {"id": "summary", "name": "get_demo_summary", "arguments": {}},
    }
    provider: MockProvider

    def scripted(messages, tools, metadata):
        assert metadata["tool_choice_mode"] == ToolChoiceMode.AUTO
        assert "tool_choice" not in metadata
        return ProviderTurn(tool_calls=[calls[name] for name in tool_order])

    provider = MockProvider(scripted)
    response = await GroundedAgent(service(), provider=provider).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "这些高风险区域主要是哪一项加权贡献最高？"}],
    ))
    assert len(provider.calls) == 1
    assert response.qualification.provider_tool_calls == list(tool_order)
    assert response.qualification.terminal_render_arbitration_used is True
    assert response.qualification.terminal_render_candidate_tools == list(tool_order)
    assert response.qualification.terminal_render_full_contract_candidates == ["list_hotspots"]
    assert response.qualification.terminal_render_selected_tool == "list_hotspots"
    assert response.qualification.terminal_render_selection_reason == "SEMANTIC_CONTRACT_FULL_COVERAGE"
    assert "最大加权贡献项" in response.answer
    assert "不表示因果关系" in response.answer
    assert response.validation.status == "PASS"
    metrics = {item["metric"] for item in response.evidence}
    assert {"hotspot_rank", "dominant_weighted_contribution", "data_mode", "model_status"}.issubset(metrics)


def test_terminal_render_selection_does_not_route_or_force_provider_tool() -> None:
    hotspots, summary = assigned_results()
    decision = arbitrator().select([summary, hotspots], hotspot_requirement(), "热点由哪项贡献主导？")
    assert decision is not None
    assert decision.candidate_tools == ("get_demo_summary", "list_hotspots")
    assert decision.selected_result.tool_name == "list_hotspots"
