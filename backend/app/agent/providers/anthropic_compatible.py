from __future__ import annotations

import time
from typing import Any

import httpx

from .base import ProviderTurn


class AnthropicCompatibleProvider:
    """Adapter for Anthropic Messages-compatible model gateways (e.g. glm-5.3-flash)."""

    name = "anthropic_compatible"

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout_seconds: float = 30.0,
        max_output_tokens: int = 2048,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_output_tokens = max_output_tokens

    async def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        metadata: dict[str, Any],
    ) -> ProviderTurn:
        started = time.perf_counter()
        system_parts: list[str] = []
        wire_messages: list[dict[str, Any]] = []
        for msg in messages:
            role = msg.get("role", "user")
            content = str(msg.get("content") or "")
            if role == "system":
                system_parts.append(content)
            elif role in {"user", "assistant"} and content:
                wire_messages.append({"role": role, "content": content})

        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_output_tokens,
            "messages": wire_messages or [{"role": "user", "content": ""}],
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        endpoint = f"{self.base_url}/v1/messages"
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(endpoint, json=payload, headers=headers)
            response.raise_for_status()
        body = response.json()
        blocks = body.get("content") or []
        text_chunks = [str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
        return ProviderTurn(
            text="\n".join(chunk for chunk in text_chunks if chunk).strip(),
            tool_calls=[],
            usage=body.get("usage") or {},
            model=body.get("model", self.model),
            latency_ms=(time.perf_counter() - started) * 1000,
            finish_reason=body.get("stop_reason"),
        )
