from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from ..schemas import CompareGridsInput, GridFilter, MethodologyTopic, QueryGridsInput


class EmptyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GridInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    grid_id: str = Field(min_length=1, max_length=128)


class HotspotsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=10, ge=1, le=10)


class MethodologyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: MethodologyTopic


class ToolDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str
    input_model: type[BaseModel]


PUBLIC_TOOL_DEFINITIONS = [
    ToolDefinition(name="get_demo_summary", description="Read the current HeatSafe demo summary and metadata.", input_model=EmptyInput),
    ToolDefinition(name="inspect_grid", description="Read complete evidence for one real analysis grid.", input_model=GridInput),
    ToolDefinition(name="list_hotspots", description="List the backend-ranked top hotspots.", input_model=HotspotsInput),
    ToolDefinition(name="compare_grids", description="Compare two to five real grid records.", input_model=CompareGridsInput),
    ToolDefinition(name="query_grids", description="Filter and sort grids using the allowlisted query fields.", input_model=QueryGridsInput),
    ToolDefinition(name="explain_risk", description="Return deterministic contribution evidence for one grid.", input_model=GridInput),
    ToolDefinition(name="get_methodology", description="Read frozen HeatSafe methodology and limitations.", input_model=MethodologyInput),
]


def tool_names() -> list[str]:
    return [definition.name for definition in PUBLIC_TOOL_DEFINITIONS]


def provider_tool_schemas() -> list[dict[str, object]]:
    """Return provider-neutral function schemas without weakening Pydantic validation."""
    return [
        {
            "type": "function",
            "function": {
                "name": definition.name,
                "description": definition.description,
                "parameters": definition.input_model.model_json_schema(),
            },
        }
        for definition in PUBLIC_TOOL_DEFINITIONS
    ]


def finalizer_tool_schema() -> dict[str, object]:
    from ..finalizer import GroundedAnswer

    return {"type": "function", "function": {"name": "submit_grounded_answer", "description": "Finalize claims with evidence IDs.", "parameters": GroundedAnswer.model_json_schema()}}
