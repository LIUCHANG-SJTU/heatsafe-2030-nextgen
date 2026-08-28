from __future__ import annotations

from .evidence import EvidenceFact, ToolResult


class EvidenceLedger:
    """Request-scoped, append-only evidence ID ledger."""

    def __init__(self) -> None:
        self._items: list[EvidenceFact] = []

    def append(self, result: ToolResult) -> ToolResult:
        assigned: list[EvidenceFact] = []
        for item in result.evidence:
            evidence_id = f"E{len(self._items) + 1}"
            fact = item.model_copy(update={"evidence_id": evidence_id})
            self._items.append(fact)
            assigned.append(fact)
        return result.model_copy(update={"evidence": assigned})

    def all(self) -> list[EvidenceFact]:
        return list(self._items)

    def for_result(self, result: ToolResult) -> list[EvidenceFact]:
        ids = {item.evidence_id for item in result.evidence}
        return [item for item in self._items if item.evidence_id in ids]
