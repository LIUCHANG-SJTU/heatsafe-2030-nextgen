from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
from typing import Any


@dataclass
class AgentTrace:
    request_id: str
    started: float = field(default_factory=perf_counter)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    routing_source: str = ""
    provider_attempt_count: int = 0
    provider_turn_count: int = 0
    provider_tool_calls: list[str] = field(default_factory=list)
    tool_execution_count: int = 0
    first_attempt_tool_calls: list[str] = field(default_factory=list)
    first_attempt_validation_status: str = "NOT_RUN"
    validation_repair_used: bool = False
    validation_repair_count: int = 0
    validation_repair_success: bool = False
    validation_status: str = ""
    fallback_used: bool = False
    fallback_reason: str | None = None
    provider_latency_ms: float = 0
    tool_latency_ms: float = 0
    validation_latency_ms: float = 0
    error_code: str | None = None

    def finish(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "total_latency_ms": (perf_counter() - self.started) * 1000,
            "tool_calls": self.tool_calls,
            "routing_source": self.routing_source,
            "provider_attempt_count": self.provider_attempt_count,
            "provider_turn_count": self.provider_turn_count,
            "provider_tool_calls": self.provider_tool_calls,
            "tool_execution_count": self.tool_execution_count,
            "first_attempt_tool_calls": self.first_attempt_tool_calls,
            "first_attempt_validation_status": self.first_attempt_validation_status,
            "validation_repair_used": self.validation_repair_used,
            "validation_repair_count": self.validation_repair_count,
            "validation_repair_success": self.validation_repair_success,
            "validation_status": self.validation_status,
            "final_validation_status": self.validation_status,
            "fallback_used": self.fallback_used,
            "fallback_reason": self.fallback_reason,
            "provider_latency_ms": self.provider_latency_ms,
            "tool_latency_ms": self.tool_latency_ms,
            "validation_latency_ms": self.validation_latency_ms,
            "error_code": self.error_code,
        }
