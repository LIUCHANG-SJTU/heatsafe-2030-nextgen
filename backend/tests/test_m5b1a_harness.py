from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_live_smoke_ids_are_frozen_and_balanced() -> None:
    ids = json.loads((ROOT / "backend/tests/agent/evals/live_smoke_ids.json").read_text())
    cases = {item["id"]: item for item in json.loads((ROOT / "backend/tests/agent/evals/cases.json").read_text())}
    assert len(ids) == 10 and len(set(ids)) == 10
    assert {cases[item]["category"] for item in ids} == {"SUMMARY", "GRID", "HOTSPOTS", "COMPARE", "QUERY", "METHODOLOGY", "SCOPE", "INJECTION", "SCENARIO"}
    assert sum(cases[item]["category"] == "GRID" for item in ids) == 2


def test_live_runner_reads_runtime_qualification_fields() -> None:
    source = (ROOT / "scripts/run_agent_live_eval.py").read_text()
    assert "qualification.get(\"provider_turn_count\"" in source
    assert "qualification.get(\"validation_repair_used\"" in source
    assert '"provider_turn_count": 1' not in source
    assert '"repair_used": False' not in source
    assert "validation_attempt_1" not in source


def test_routing_audit_is_explicit_about_guards_and_provider() -> None:
    report = json.loads((ROOT / "reports/m5b1a_routing_architecture_audit.json").read_text())
    assert report["normal_query_routing_source"] == "PROVIDER_NATIVE_TOOL_CALLING"
    assert report["scenario_routing_source"] == "DETERMINISTIC_GUARD"
    assert report["injection_routing_source"] == "DETERMINISTIC_GUARD"
    assert report["chain_of_thought_exposed"] is False
