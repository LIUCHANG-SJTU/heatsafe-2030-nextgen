from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .evidence import EvidenceFact
from .schemas import MapAction
from .validator import AgentResponseValidator


class GroundedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=2000)
    evidence_ids: list[str] = Field(default_factory=list)


class GroundedAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claims: list[GroundedClaim] = Field(min_length=1, max_length=12)
    limitations: list[str] = Field(default_factory=list, max_length=8)
    map_actions: list[MapAction] = Field(default_factory=list, max_length=8)


class GroundedFinalizer:
    """Internal finalizer contract; only validated claims may become public text."""

    def __init__(self) -> None:
        self.validator = AgentResponseValidator()

    def finalize(self, answer: GroundedAnswer, evidence: list[EvidenceFact]) -> str:
        by_id = {item.evidence_id for item in evidence}
        if any(ref not in by_id for claim in answer.claims for ref in claim.evidence_ids):
            raise ValueError("finalizer references unknown evidence")
        text = "\n".join(f"{claim.text} " + " ".join(f"[{ref}]" for ref in claim.evidence_ids) for claim in answer.claims)
        if answer.limitations:
            text += "\n" + " ".join(answer.limitations)
        validation = self.validator.validate(text, evidence, answer.map_actions)
        if validation.status != "PASS":
            raise ValueError("finalizer output failed validation: " + "; ".join(validation.errors))
        return text
