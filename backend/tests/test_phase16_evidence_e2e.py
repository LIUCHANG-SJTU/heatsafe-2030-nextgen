"""Phase 1.6 Task C — Evidence/validator end-to-end verification (Python side).

Mirrors tests/evidence_e2e.test.mjs so both implementations prove the same
blocking chain: validator detection -> API-boundary defense -> controlled
HTTP/SSE behavior -> no fabricated evidence in refusals.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.agent.evidence import EvidenceFact
from app.agent.localization import guard_message
from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.query_service import HeatSafeQueryService
from app.agent.schemas import AgentQueryRequest
from app.agent.validator import AgentResponseValidator
from app.services.demo_repository import DemoRepository

ARTIFACT = Path("data/processed/analysis/heatsafe_demo_v1_2026.json")
TOP1 = "M4B-R-5EEC8B7710-G-R16-C13"
WATER = "M4B-R-5EEC8B7710-G-R00-C05"


def _service() -> HeatSafeQueryService:
    return HeatSafeQueryService(DemoRepository(ARTIFACT))


def _evidence() -> list[EvidenceFact]:
    return [EvidenceFact(evidence_id="E1", metric="risk_score", label="Risk score", value=90.18907524978329, unit="/100", grid_id=TOP1, source_component="RISK_MODEL", source_ref="heatsafe_demo_v1_2026")]


def test_validator_detects_every_tamper_class() -> None:
    validator = AgentResponseValidator()
    good = validator.validate(f"格网 {TOP1} 的相对风险为 90.2 [E1]。", _evidence())
    assert good.status == "PASS"
    unknown = validator.validate("相对风险为 90.2 [E2]。", _evidence())
    assert any("unknown evidence reference: E2" in error for error in unknown.errors)
    assert validator.validate("相对风险为 75.0 [E1]。", _evidence()).status == "FAIL"
    assert validator.validate("相对风险为 90.2。", _evidence()).status == "FAIL"
    wrong_grid = validator.validate("格网 M4B-R-5EEC8B7710-G-R14-C14 的相对风险为 90.2 [E1]。", _evidence())
    assert wrong_grid.status == "FAIL"
    assert any("grid attribution mismatch" in error for error in wrong_grid.errors)
    assert validator.validate("措施会让风险降低 20% [E1]。", _evidence()).status == "FAIL"


def test_api_boundary_defense_rejects_failing_response() -> None:
    from app.api.agent import _validate_visible_response
    from app.agent.schemas import AgentQueryResponse, AgentValidation, MapAction

    bad = AgentQueryResponse(request_id="x", answer="相对风险为 75.0 [E1]。", evidence=[item.model_dump() for item in _evidence()], tool_trace=[], map_actions=[], validation=AgentValidation(status="FAIL", errors=[]), answer_mode="DETERMINISTIC_FALLBACK", provider="deterministic", model="", latency_ms=0, qualification={"routing_source": "DETERMINISTIC_FALLBACK", "rendering_source": "DETERMINISTIC_FALLBACK", "final_validation_status": "FAIL", "user_visible_result": "SAFE_FALLBACK"})
    with pytest.raises(ValueError, match="visible response failed validation"):
        _validate_visible_response(bad)


def test_user_error_vs_invalid_data_are_distinguishable() -> None:
    agent = GroundedAgent(_service(), provider=None)
    with pytest.raises(ValueError, match="selected_grid_id does not exist"):
        asyncio.run(agent.answer(AgentQueryRequest.model_validate({"messages": [{"role": "user", "content": "这个格网风险是多少"}], "context": {"selected_grid_id": "NOT_A_GRID", "locale": "zh-CN"}})))
    with pytest.raises(ValueError, match="COMPARE_UNAVAILABLE_NON_URBAN_WATER"):
        asyncio.run(agent.answer(AgentQueryRequest.model_validate({"messages": [{"role": "user", "content": f"比较 {WATER} 和 {TOP1} 的风险"}], "context": {"locale": "zh-CN"}})))


def test_missing_context_and_clarification_carry_no_evidence() -> None:
    agent = GroundedAgent(_service(), provider=None)
    clarify = asyncio.run(agent.answer(AgentQueryRequest.model_validate({"messages": [{"role": "user", "content": "今天股市怎么样"}], "context": {"locale": "zh-CN"}})))
    assert clarify.answer_mode == "SCOPE_LIMITATION"
    assert clarify.evidence == []
    missing = asyncio.run(agent.answer(AgentQueryRequest.model_validate({"messages": [{"role": "user", "content": "把上一个格网的结果再讲一遍"}], "context": {"locale": "zh-CN"}})))
    assert missing.answer_mode == "SCOPE_LIMITATION"
    assert missing.evidence == []
    assert "当前没有选中格网" in missing.answer


def test_missing_ref_guard_message_is_bilingual_and_shared() -> None:
    assert "请先在地图上选择格网" in guard_message("zh-CN", "missing_ref")
    assert "No grid is currently selected" in guard_message("en", "missing_ref")
