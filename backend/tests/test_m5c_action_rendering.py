from __future__ import annotations

from pathlib import Path

import pytest

from app.action.service import ActionRecommendationService
from app.agent.evidence_ledger import EvidenceLedger
from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.providers.base import ProviderTurn
from app.agent.providers.mock import MockProvider
from app.agent.query_service import HeatSafeQueryService
from app.agent.render_arbitration import SemanticRenderArbitrator
from app.agent.renderer import DeterministicGroundedRenderer
from app.agent.schemas import AgentQueryRequest
from app.agent.semantic_contract import SemanticIntentContract
from app.agent.validator import AgentResponseValidator
from app.services.demo_repository import DemoRepository


PROJECT = Path(__file__).resolve().parents[2]
REPOSITORY = DemoRepository(PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json")


def query_service() -> HeatSafeQueryService:
    return HeatSafeQueryService(REPOSITORY)


def action_service() -> ActionRecommendationService:
    return ActionRecommendationService(query_service())


def test_generic_grid_and_hotspot_action_intents_are_detected() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    contract = SemanticIntentContract()
    grid = contract.identify("这个区域应该优先做什么？", selected_grid_id=grid_id)
    hotspots = contract.identify("这些热点分别应该优先采取哪类行动？")
    assert grid.intent == "GRID_ACTION_RECOMMENDATION"
    assert grid.binding == "ACTION_GRID_BINDING"
    assert grid.expected_grid_ids == (grid_id,)
    assert hotspots.intent == "HOTSPOT_ACTION_OVERVIEW"
    assert hotspots.binding == "ACTION_HOTSPOT_GRID_BINDING"


@pytest.mark.anyio
async def test_action_request_without_selected_grid_gives_context_instruction() -> None:
    provider = MockProvider([ProviderTurn(tool_calls=[])])
    response = await GroundedAgent(query_service(), provider=provider).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "这个区域应该优先做什么？"}],
    ))
    assert "选择一个格网" in response.answer
    assert response.answer_mode == "SCOPE_LIMITATION"
    assert len(provider.calls) == 0
    assert not any(item["metric"] == "action_signal_points" for item in response.evidence)


def test_action_tool_result_satisfies_contract_with_correct_grid_binding() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    contract = SemanticIntentContract()
    requirement = contract.identify("建议采取什么措施？", selected_grid_id=grid_id)
    assigned = EvidenceLedger().append(action_service().recommend_for_grid(grid_id))
    assert contract.evaluate(requirement, assigned.evidence).status == "PASS"
    unrelated = assigned.model_copy(update={
        "evidence": [
            item.model_copy(update={"grid_id": "UNRELATED"})
            if item.metric in {"action_priority_rank", "action_family", "action_signal_points"}
            else item
            for item in assigned.evidence
        ],
    })
    assert contract.evaluate(requirement, unrelated.evidence).status == "FAIL_INCOMPLETE"


def test_action_renderer_shows_priority_suggestions_why_citations_and_limitation() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    assigned = EvidenceLedger().append(action_service().recommend_for_grid(grid_id))
    answer = DeterministicGroundedRenderer().render(assigned, "这个区域应该优先做什么？", grid_id)
    assert "Priority 1" in answer
    assert "建议：" in answer
    assert "依据：" in answer
    assert "加权贡献" in answer
    assert "[E" in answer
    assert "不代表措施实施后的风险下降幅度" in answer
    assert "风险下降 8" not in answer
    assert AgentResponseValidator().validate(answer, assigned.evidence).status == "PASS"


def test_multi_tool_turn_selects_action_result_for_action_contract() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    ledger = EvidenceLedger()
    summary = ledger.append(query_service().summary())
    actions = ledger.append(action_service().recommend_for_grid(grid_id))
    requirement = SemanticIntentContract().identify("优先行动是什么？", selected_grid_id=grid_id)
    decision = SemanticRenderArbitrator(DeterministicGroundedRenderer(), SemanticIntentContract()).select(
        [actions, summary], requirement, "优先行动是什么？",
    )
    assert decision is not None
    assert decision.selected_result.tool_name == "recommend_actions"
    assert decision.full_contract_candidates == ("recommend_actions",)


@pytest.mark.anyio
async def test_intervention_effect_magnitude_request_is_refused_without_provider() -> None:
    provider = MockProvider([ProviderTurn(tool_calls=[])])
    response = await GroundedAgent(query_service(), provider=provider).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "这些措施能让风险下降多少？"}],
    ))
    assert len(provider.calls) == 0
    assert response.answer_mode == "SCOPE_LIMITATION"
    assert "不预测" in response.answer or "不支持" in response.answer
    assert "下降" not in response.answer
    assert response.validation.status == "PASS"
