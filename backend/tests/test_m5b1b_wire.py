from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.providers.openai_compatible import OpenAICompatibleProvider
from app.agent.providers.base import ToolChoiceMode
from app.agent.query_service import HeatSafeQueryService
from app.agent.schemas import AgentQueryRequest
from app.agent.tools.contracts import provider_tool_schemas
from app.services.demo_repository import DemoRepository


PROJECT = Path(__file__).resolve().parents[2]


class _Response:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return {
            "choices": [{"message": {"content": "ok", "tool_calls": []}, "finish_reason": "stop"}],
            "model": "wire-test",
            "usage": {"completion_tokens": 17},
        }


class _Client:
    payload: dict[str, Any] | None = None

    def __init__(self, **_: Any) -> None:
        pass

    async def __aenter__(self) -> "_Client":
        return self

    async def __aexit__(self, *_: Any) -> None:
        return None

    async def post(self, _: str, *, json: dict[str, Any], headers: dict[str, str]) -> _Response:
        self.payload = json
        return _Response()


class _ScriptedResponse(_Response):
    def __init__(self, tool_name: str, arguments: dict[str, Any]) -> None:
        self.tool_name = tool_name
        self.arguments = arguments

    def json(self) -> dict[str, Any]:
        return {
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": f"call-{self.tool_name}",
                        "type": "function",
                        "function": {
                            "name": self.tool_name,
                            "arguments": json.dumps(self.arguments),
                        },
                    }],
                },
                "finish_reason": "tool_calls",
            }],
            "model": "wire-test",
            "usage": {"completion_tokens": 5},
        }


class _ScriptedClient(_Client):
    def __init__(self) -> None:
        self.payloads: list[dict[str, Any]] = []

    async def post(self, _: str, *, json: dict[str, Any], headers: dict[str, str]) -> _ScriptedResponse:
        self.payloads.append(json)
        if len(self.payloads) == 1:
            return _ScriptedResponse("get_methodology", {"topic": "overview"})
        return _ScriptedResponse("get_demo_summary", {})


@pytest.mark.anyio
async def test_openai_compatible_multiturn_wire_preserves_tool_call_protocol(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _Client()
    monkeypatch.setattr("httpx.AsyncClient", lambda **kwargs: client)
    provider = OpenAICompatibleProvider("https://provider.example/v1", "test-key", "test-model")
    turn = await provider.complete(
        [
            {"role": "user", "content": "inspect"},
            {"role": "assistant", "content": None, "tool_calls": [{"id": "call-1", "name": "inspect_grid", "arguments": {"grid_id": "G1"}}]},
            {"role": "tool", "tool_call_id": "call-1", "name": "inspect_grid", "content": "{\"evidence\": [{\"evidence_id\": \"E1\"}]}"},
        ],
        [],
        {},
    )
    assert client.payload is not None
    assert client.payload["max_tokens"] == 4096
    assert "thinking" not in client.payload
    messages = client.payload["messages"]
    assert messages[1]["role"] == "assistant"
    assert messages[1]["tool_calls"][0]["id"] == "call-1"
    assert messages[1]["tool_calls"][0]["function"]["arguments"] == '{"grid_id":"G1"}'
    assert messages[2] == {"role": "tool", "tool_call_id": "call-1", "name": "inspect_grid", "content": '{"evidence": [{"evidence_id": "E1"}]}' }
    assert turn.finish_reason == "stop"
    assert turn.usage["completion_tokens"] == 17


@pytest.mark.anyio
async def test_openai_compatible_sends_explicit_disabled_thinking(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _Client()
    monkeypatch.setattr("httpx.AsyncClient", lambda **kwargs: client)
    provider = OpenAICompatibleProvider(
        "https://provider.example/v1",
        "test-key",
        "glm-5.2",
        thinking_mode="disabled",
    )
    await provider.complete([{"role": "user", "content": "READY"}], [], {})
    assert client.payload is not None
    assert client.payload["thinking"] == {"type": "disabled"}
    assert provider.thinking_mode == "disabled"


def test_openai_compatible_rejects_unknown_thinking_mode() -> None:
    with pytest.raises(ValueError, match="thinking_mode"):
        OpenAICompatibleProvider("https://provider.example/v1", "test-key", "test-model", thinking_mode="sometimes")


@pytest.mark.anyio
async def test_planning_auto_tool_choice_outbound_json(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _Client()
    monkeypatch.setattr("httpx.AsyncClient", lambda **kwargs: client)
    provider = OpenAICompatibleProvider("https://provider.example/v1", "test-key", "test-model")
    await provider.complete(
        [{"role": "user", "content": "plan"}],
        provider_tool_schemas(),
        {"tool_choice_mode": ToolChoiceMode.AUTO},
    )
    assert client.payload is not None
    assert client.payload["tool_choice"] == "auto"


@pytest.mark.anyio
async def test_evidence_completion_required_tool_choice_outbound_json(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _Client()
    monkeypatch.setattr("httpx.AsyncClient", lambda **kwargs: client)
    provider = OpenAICompatibleProvider("https://provider.example/v1", "test-key", "test-model")
    tools = provider_tool_schemas()
    await provider.complete(
        [{"role": "user", "content": "complete evidence"}],
        tools,
        {"tool_choice_mode": ToolChoiceMode.REQUIRED},
    )
    assert client.payload is not None
    assert client.payload["tool_choice"] == "required"
    assert isinstance(client.payload["tool_choice"], str)
    assert len(client.payload["tools"]) == 9  # Phase 2.0: get_data_times joins the toolset
    assert "submit_grounded_answer" not in {
        item["function"]["name"] for item in client.payload["tools"]
    }


@pytest.mark.anyio
async def test_evidence_completion_wire_uses_filtered_tools_and_generic_required(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _ScriptedClient()
    monkeypatch.setattr("httpx.AsyncClient", lambda **kwargs: client)
    provider = OpenAICompatibleProvider("https://provider.example/v1", "test-key", "glm-5.3-flash")
    repository = DemoRepository(PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json")
    response = await GroundedAgent(HeatSafeQueryService(repository), provider=provider).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "这个 Demo 的风险范围是什么？"}],
    ))
    assert len(client.payloads) == 2
    planning, completion = client.payloads
    assert planning["tool_choice"] == "auto"
    assert {item["function"]["name"] for item in planning["tools"]} == {
        item["function"]["name"] for item in provider_tool_schemas()
    }
    assert completion["tool_choice"] == "required"
    assert isinstance(completion["tool_choice"], str)
    assert [item["function"]["name"] for item in completion["tools"]] == ["get_demo_summary"]
    assert "submit_grounded_answer" not in {
        item["function"]["name"] for item in completion["tools"]
    }
    assert response.qualification.semantic_completion_capability_filter_used is True
    assert response.qualification.semantic_completion_selected_tool == "get_demo_summary"
