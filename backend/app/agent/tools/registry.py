from __future__ import annotations

from typing import Any, Callable

from ..query_service import HeatSafeQueryService
from ..schemas import CompareGridsInput, QueryGridsInput
from .contracts import EmptyInput, GridInput, HotspotsInput, MethodologyInput, tool_names


class ToolRegistry:
    def __init__(self, service: HeatSafeQueryService) -> None:
        self.service = service
        self._handlers: dict[str, Callable[[Any], Any]] = {
            "get_demo_summary": lambda _: service.summary(),
            "inspect_grid": lambda request: service.inspect(request.grid_id),
            "list_hotspots": lambda request: service.hotspots(request.limit),
            "compare_grids": service.compare,
            "query_grids": service.query,
            "explain_risk": lambda request: service.explain(request.grid_id),
            "get_methodology": lambda request: service.methodology(request.topic),
        }
        self._models: dict[str, type[Any]] = {
            "get_demo_summary": EmptyInput,
            "inspect_grid": GridInput,
            "list_hotspots": HotspotsInput,
            "compare_grids": CompareGridsInput,
            "query_grids": QueryGridsInput,
            "explain_risk": GridInput,
        }

    @property
    def names(self) -> list[str]:
        return tool_names()

    def execute(self, name: str, payload: dict[str, Any] | Any):
        if name not in self._handlers:
            raise ValueError(f"unknown public tool: {name}")
        if name == "get_methodology":
            request = payload if hasattr(payload, "topic") else MethodologyInput.model_validate(payload)
        else:
            model = self._models[name]
            request = payload if isinstance(payload, model) else model.model_validate(payload)
        return self._handlers[name](request)
