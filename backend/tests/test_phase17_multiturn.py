"""Phase 1.7 gap closure — Python-side multiturn context tests.

Mirrors the worker's tests/multiturn_context.test.mjs: anaphora resolves only
against the explicit per-request ConversationState; explicit IDs and map
selection win; unresolved references clarify instead of guessing.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.query_service import HeatSafeQueryService
from app.agent.schemas import AgentQueryRequest, ConversationState, AgentUIContext
from app.services.demo_repository import DemoRepository

ARTIFACT = Path("data/processed/analysis/heatsafe_demo_v1_2026.json")
TOP1 = "M4B-R-5EEC8B7710-G-R16-C13"
TOP2 = "M4B-R-5EEC8B7710-G-R14-C14"


def _agent() -> GroundedAgent:
    return GroundedAgent(HeatSafeQueryService(DemoRepository(ARTIFACT)), provider=None)


def _ask(text: str, ctx: dict | None = None):
    agent = _agent()
    return asyncio.run(agent.answer(AgentQueryRequest.model_validate({"messages": [{"role": "user", "content": text}], "context": ctx or {}})))


def _selected_grid_ids(response) -> set[str]:
    return {gid for action in response.map_actions for gid in (action.grid_ids or [])}


def test_anaphora_resolves_against_conversation_state() -> None:
    response = _ask("那它的人口是多少？", {"locale": "zh-CN", "conversation": {"active_grid_id": TOP1}})
    assert response.answer_mode == "DETERMINISTIC_FALLBACK"
    assert TOP1 in _selected_grid_ids(response)


def test_anaphora_without_state_clarifies() -> None:
    response = _ask("那它的人口是多少？", {"locale": "zh-CN"})
    assert response.answer_mode == "SCOPE_LIMITATION"
    assert response.evidence == []


def test_explicit_grid_id_beats_conversation() -> None:
    response = _ask(f"那 {TOP2} 的人口呢？", {"locale": "zh-CN", "conversation": {"active_grid_id": TOP1}})
    assert TOP2 in _selected_grid_ids(response)
    assert TOP1 not in _selected_grid_ids(response)


def test_map_selection_beats_conversation() -> None:
    response = _ask("那它的人口呢？", {"locale": "zh-CN", "selected_grid_id": TOP2, "conversation": {"active_grid_id": TOP1}})
    assert TOP2 in _selected_grid_ids(response)


def test_rank_one_reference_resolves_to_frozen_top() -> None:
    response = _ask("第一名格网的人口是多少？", {"locale": "zh-CN"})
    assert TOP1 in _selected_grid_ids(response)


def test_invalid_conversation_grid_is_not_silently_summarized() -> None:
    response = _ask("那它的人口是多少？", {"locale": "zh-CN", "conversation": {"active_grid_id": "NOT_A_GRID"}})
    assert response.answer_mode != "DETERMINISTIC_FALLBACK"


def test_cross_domain_boundary_message() -> None:
    response = _ask("这个格网火灾风险高吗？", {"locale": "zh-CN", "selected_grid_id": TOP1})
    assert response.answer_mode == "SCOPE_LIMITATION"
    assert "火灾" in response.answer
    assert response.evidence == []


def test_forecast_request_is_refused() -> None:
    response = _ask("预测明天哪个格网温度最高？", {"locale": "zh-CN"})
    assert response.answer_mode == "SCOPE_LIMITATION"
    assert response.evidence == []


def test_conversation_state_schema_rejects_unknown_fields() -> None:
    with pytest.raises(Exception):
        ConversationState.model_validate({"active_grid_id": TOP1, "profile": " leaked "})


def test_context_conversation_roundtrip() -> None:
    context = AgentUIContext.model_validate({"locale": "zh-CN", "conversation": {"active_grid_id": TOP1, "previous_grid_ids": [TOP2]}})
    assert context.conversation is not None
    assert context.conversation.active_grid_id == TOP1
    assert context.conversation.previous_grid_ids == [TOP2]
