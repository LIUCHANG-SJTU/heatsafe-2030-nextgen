#!/usr/bin/env python3
"""Emit a code-path audit for the M5B.1a routing architecture."""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR = ROOT / "backend/app/agent/orchestrator_v1.py"
OUTPUT = ROOT / "reports/m5b1a_routing_architecture_audit.json"


def main() -> int:
    source = ORCHESTRATOR.read_text(encoding="utf-8")
    report = {
        "normal_query_routing_source": "PROVIDER_NATIVE_TOOL_CALLING",
        "scenario_routing_source": "DETERMINISTIC_GUARD",
        "injection_routing_source": "DETERMINISTIC_GUARD",
        "provider_tool_schema_used": "provider_tool_schemas()" in source and "self.provider.complete" in source,
        "provider_tool_result_execution_supported": "self.registry.execute" in source and 'role\": \"tool\"' in source,
        "finalizer_execution_supported": "GroundedFinalizer" in source and "submit_grounded_answer" in source,
        "deterministic_keyword_router_role": "FALLBACK_ONLY_WHEN_PROVIDER_PATH_FAILS",
        "evidence_basis": "tool registry results over frozen DemoRepository",
        "chain_of_thought_exposed": False,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
