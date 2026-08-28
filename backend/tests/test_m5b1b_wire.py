from __future__ import annotations

from typing import Any

import pytest

from app.agent.providers.openai_compatible import OpenAICompatibleProvider


class _Response:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return {"choices": [{"message": {"content": "ok", "tool_calls": []}}], "model": "wire-test"}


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


@pytest.mark.anyio
async def test_openai_compatible_multiturn_wire_preserves_tool_call_protocol(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _Client()
    monkeypatch.setattr("httpx.AsyncClient", lambda **kwargs: client)
    provider = OpenAICompatibleProvider("https://provider.example/v1", "test-key", "test-model")
    await provider.complete(
        [
            {"role": "user", "content": "inspect"},
            {"role": "assistant", "content": None, "tool_calls": [{"id": "call-1", "name": "inspect_grid", "arguments": {"grid_id": "G1"}}]},
            {"role": "tool", "tool_call_id": "call-1", "name": "inspect_grid", "content": "{\"evidence\": [{\"evidence_id\": \"E1\"}]}"},
        ],
        [],
        {},
    )
    assert client.payload is not None
    messages = client.payload["messages"]
    assert messages[1]["role"] == "assistant"
    assert messages[1]["tool_calls"][0]["id"] == "call-1"
    assert messages[1]["tool_calls"][0]["function"]["arguments"] == '{"grid_id":"G1"}'
    assert messages[2] == {"role": "tool", "tool_call_id": "call-1", "name": "inspect_grid", "content": '{"evidence": [{"evidence_id": "E1"}]}' }
