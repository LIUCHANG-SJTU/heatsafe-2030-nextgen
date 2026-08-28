from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
from typing import Any


@dataclass
class AgentTrace:
    request_id: str
    started: float = field(default_factory=perf_counter)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    validation_status: str = ""
    fallback_used: bool = False
    error_code: str | None = None

    def finish(self) -> dict[str, Any]:
        return {"request_id": self.request_id, "total_latency_ms": (perf_counter() - self.started) * 1000, "tool_calls": self.tool_calls, "validation_status": self.validation_status, "fallback_used": self.fallback_used, "error_code": self.error_code}
