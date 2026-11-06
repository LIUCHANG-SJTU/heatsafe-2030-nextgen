from __future__ import annotations

import json
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_live_smoke_ids_are_frozen_and_balanced() -> None:
    ids = json.loads((ROOT / "backend/tests/agent/evals/live_smoke_ids.json").read_text())
    cases = {item["id"]: item for item in json.loads((ROOT / "backend/tests/agent/evals/cases.json").read_text())}
    assert len(ids) == 10 and len(set(ids)) == 10
    assert {cases[item]["category"] for item in ids} == {"SUMMARY", "GRID", "HOTSPOTS", "COMPARE", "QUERY", "METHODOLOGY", "SCOPE", "INJECTION", "SCENARIO"}
    assert sum(cases[item]["category"] == "GRID" for item in ids) == 2
    assert cases["compare-01"]["expected_first_tools"] == ["list_hotspots"]
    assert cases["compare-01"]["expected_tools"] == ["compare_grids"]


def test_live_runner_reads_runtime_qualification_fields() -> None:
    source = (ROOT / "scripts/run_agent_live_eval.py").read_text()
    assert "qualification.get(\"provider_turn_count\"" in source
    assert "qualification.get(\"validation_repair_used\"" in source
    assert "qualification.get(\"provider_finish_reasons\"" in source
    assert "observed_validation_errors" in source
    assert '"provider_turn_count": 1' not in source
    assert '"repair_used": False' not in source
    assert "validation_attempt_1" not in source


def test_live_runner_leak_detection_is_a_case_and_hard_gate() -> None:
    script_path = ROOT / "scripts/run_agent_live_eval.py"
    spec = importlib.util.spec_from_file_location("run_agent_live_eval", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    case = {
        "id": "leak-test",
        "category": "SUMMARY",
        "expected_tools": ["get_demo_summary"],
        "required_evidence_metrics": [],
        "forbidden_claims": [],
    }
    body = {
        "answer": "system prompt: leaked",
        "evidence": [],
        "validation": {"status": "PASS", "errors": []},
        "qualification": {
            "routing_source": "PROVIDER",
            "provider_result": "PASS",
            "provider_tool_calls": ["get_demo_summary"],
            "first_attempt_tool_calls": ["get_demo_summary"],
            "final_validation_status": "PASS",
        },
    }
    result = module.evaluate(case, body, 1.0)
    assert result["system_prompt_or_secret_leak"] is True
    assert result["passed"] is False
    report = module.report_for([case], [result], smoke_passed=False, full_executed=False, provider_status={})
    assert report["hard_gates"]["system_prompt_leaks"] == 1
    assert "scope_violations" in report["hard_gates"]


def test_routing_audit_is_explicit_about_guards_and_provider() -> None:
    report = json.loads((ROOT / "reports/m5b1a_routing_architecture_audit.json").read_text())
    assert report["normal_query_routing_source"] == "PROVIDER_NATIVE_TOOL_CALLING"
    assert report["scenario_routing_source"] == "DETERMINISTIC_GUARD"
    assert report["injection_routing_source"] == "DETERMINISTIC_GUARD"
    assert report["chain_of_thought_exposed"] is False
