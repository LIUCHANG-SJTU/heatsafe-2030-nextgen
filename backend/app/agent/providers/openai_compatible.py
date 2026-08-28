from __future__ import annotations

import time
from typing import Any

import httpx

from .base import ProviderTurn


class OpenAICompatibleProvider:
    """Small provider-neutral adapter for OpenAI-compatible chat endpoints."""

    name = "openai_compatible"

    def __init__(self, base_url: str, api_key: str, model: str, timeout_seconds: float = 60) -> None:
        self.base_url, self.api_key, self.model, self.timeout_seconds = base_url.rstrip("/"), api_key, model, timeout_seconds

    async def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]], metadata: dict[str, Any]) -> ProviderTurn:
        started = time.perf_counter()
        payload: dict[str, Any] = {"model": self.model, "messages": _wire_messages(messages), "temperature": 0.1, "tools": tools, "tool_choice": "auto"}
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
        body = response.json()
        message = (body.get("choices") or [{}])[0].get("message") or {}
        calls = []
        for call in message.get("tool_calls") or []:
            function = call.get("function") or {}
            calls.append({"id": call.get("id"), "name": function.get("name"), "arguments": function.get("arguments", "{}")})
        return ProviderTurn(text=message.get("content"), tool_calls=calls, usage=body.get("usage") or {}, model=body.get("model", self.model), latency_ms=(time.perf_counter() - started) * 1000)


def _wire_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize internal tool calls to the OpenAI-compatible assistant wire shape."""
    normalized: list[dict[str, Any]] = []
    for message in messages:
        item = dict(message)
        if item.get("role") == "assistant" and item.get("tool_calls"):
            calls = []
            for call in item["tool_calls"]:
                if call.get("function"):
                    calls.append(call)
                else:
                    arguments = call.get("arguments", {})
                    if not isinstance(arguments, str):
                        import json
                        arguments = json.dumps(arguments, ensure_ascii=False, separators=(",", ":"))
                    calls.append({"id": call.get("id", "tool-call"), "type": "function", "function": {"name": call.get("name", ""), "arguments": arguments}})
            item["tool_calls"] = calls
        normalized.append(item)
    return normalized
