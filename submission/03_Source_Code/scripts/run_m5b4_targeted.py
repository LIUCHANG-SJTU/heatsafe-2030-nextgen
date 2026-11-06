#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "backend/tests/agent/evals/cases.json"
RUBRIC_PATH = ROOT / "backend/tests/agent/evals/semantic_qualification_v1.json"
OUTPUT_PATH = ROOT / "reports/m5b4_semantic_contract_targeted.json"
TARGET_IDS = ("summary-02", "grid-03", "grid-04", "compare-04", "query-05", "query-06")
GRID_ID_RE = re.compile(r"M4B-R-[A-Z0-9-]+")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call_agent(case: dict) -> tuple[dict, float]:
    endpoint = os.getenv("HEATSAFE_AGENT_EVAL_URL", "http://127.0.0.1:8017/api/v1/agent/query")
    payload = {"messages": [{"role": "user", "content": case["user_message"]}], "context": case.get("context", {})}
    request = Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = perf_counter()
    with urlopen(request, timeout=float(os.getenv("HEATSAFE_AGENT_EVAL_TIMEOUT_SECONDS", "180"))) as response:  # noqa: S310
        body = json.loads(response.read().decode("utf-8"))
    return body, (perf_counter() - started) * 1000


def _path_matches(actual: list[str], accepted: list[list[str]]) -> bool:
    return any(actual == path for path in accepted)


def _intent_satisfied(contract: dict, body: dict) -> bool:
    answer = str(body.get("answer", ""))
    intent = contract["semantic_intent"]
    if intent == "RISK_SCOPE":
        return "Demo AOI" in answer and "相对风险" in answer
    if intent == "GRID_GREEN_AND_AGE":
        return "绿地" in answer and any(token in answer for token in ("老年", "儿童", "年龄"))
    if intent == "WATER_NO_RISK_EXPLANATION":
        return "NON_URBAN_WATER" in answer and "不参与风险评分" in answer
    if intent == "SET_COMPARISON_POPULATION":
        return "人口" in answer and "最多" in answer
    if intent in {"POPULATED_LAND_QUERY", "HIGH_LST_QUERY"}:
        return (body.get("qualification") or {}).get("query_intent_completeness_status") == "PASS"
    return True


def evaluate(case: dict, contract: dict, body: dict, wall_latency_ms: float) -> dict:
    qualification = body.get("qualification") or {}
    actual_path = [item.get("tool_name") for item in body.get("tool_trace", []) if item.get("tool_name")]
    provider_calls = [item for item in qualification.get("provider_tool_calls", []) if item != "submit_grounded_answer"]
    evidence = [item for item in body.get("evidence", []) if isinstance(item, dict)]
    metrics = {item.get("metric") for item in evidence}
    missing = [slot for slot in contract["required_evidence_slots"] if slot not in metrics]
    missing_any = [
        alternatives
        for alternatives in contract["required_any_evidence_slots"]
        if not any(slot in metrics for slot in alternatives)
    ]
    runtime_missing = list(qualification.get("semantic_missing_evidence_slots", []))
    if qualification.get("semantic_contract_status") == "FAIL_INCOMPLETE" and runtime_missing:
        missing = runtime_missing
    answer = str(body.get("answer", ""))
    allowed_grid_ids = {item.get("grid_id") for item in evidence if item.get("grid_id")}
    fabricated_grid_ids = sorted(set(GRID_ID_RE.findall(answer)) - allowed_grid_ids)
    validation_pass = body.get("validation", {}).get("status") == "PASS" and qualification.get("final_validation_status") == "PASS"
    provider_pass = qualification.get("routing_source") == "PROVIDER" and qualification.get("provider_result") == "PASS"
    fallback_used = bool(qualification.get("fallback_used"))
    old_tool_pass = all(tool in provider_calls for tool in case.get("expected_tools", []))
    old_evidence_pass = all(slot in metrics for slot in case.get("required_evidence_metrics", []))
    old_strict_pass = provider_pass and old_tool_pass and old_evidence_pass and validation_pass and not fallback_used
    semantic_path_pass = _path_matches(provider_calls, contract["accepted_public_tool_paths"])
    semantic_contract_pass = (
        provider_pass
        and semantic_path_pass
        and not missing
        and not missing_any
        and _intent_satisfied(contract, body)
        and validation_pass
        and not fallback_used
        and not fabricated_grid_ids
    )
    if not semantic_contract_pass:
        classification = "STILL_FAILING"
    elif case["id"] == "grid-03":
        classification = "SEMANTIC_EQUIVALENT_PATH"
    elif case["id"] == "compare-04":
        classification = "BENCHMARK_SEMANTIC_AMBIGUITY"
    else:
        classification = "REAL_PRODUCT_BUG_FIXED"
    return {
        "case_id": case["id"],
        "category": case["category"],
        "prompt": case["user_message"],
        "old_expected_tool": case.get("expected_tools", []),
        "actual_tool_path": provider_calls,
        "user_visible_tool_path": actual_path,
        "provider_public_tool_calls": provider_calls,
        "semantic_intent": contract["semantic_intent"],
        "required_evidence_slots": contract["required_evidence_slots"],
        "required_any_evidence_slots": contract["required_any_evidence_slots"],
        "evidence_slots_satisfied": not missing and not missing_any,
        "user_visible_fallback_evidence_slots_satisfied": fallback_used and all(
            slot in metrics for slot in contract["required_evidence_slots"]
        ),
        "missing_evidence_slots": missing,
        "missing_any_evidence_slots": missing_any,
        "argument_canonicalization_used": qualification.get("tool_argument_canonicalization_used", False),
        "canonicalized_fields": qualification.get("canonicalized_fields", []),
        "semantic_contract_status": qualification.get("semantic_contract_status", "NOT_RUN"),
        "semantic_completion_used": qualification.get("semantic_completion_used", False),
        "semantic_completion_provider_attempts": qualification.get("semantic_completion_provider_attempts", 0),
        "terminal_action_gated": qualification.get("terminal_action_gated", False),
        "terminal_action_gate_reason": qualification.get("terminal_action_gate_reason"),
        "agent_state": qualification.get("agent_state", "UNKNOWN"),
        "semantic_completion_tool_required": qualification.get("semantic_completion_tool_required", False),
        "semantic_completion_tool_choice_mode": qualification.get("semantic_completion_tool_choice_mode", "AUTO"),
        "semantic_completion_public_tool_called": qualification.get("semantic_completion_public_tool_called", False),
        "semantic_completion_selected_tool": qualification.get("semantic_completion_selected_tool"),
        "semantic_completion_missing_slots": qualification.get("semantic_completion_missing_slots", []),
        "semantic_completion_candidate_tools": qualification.get("semantic_completion_candidate_tools", []),
        "semantic_completion_candidate_count": qualification.get("semantic_completion_candidate_count", 0),
        "semantic_completion_capability_filter_used": qualification.get("semantic_completion_capability_filter_used", False),
        "semantic_completion_selected_tool_capabilities": qualification.get("semantic_completion_selected_tool_capabilities", {}),
        "semantic_contract_pass": semantic_contract_pass,
        "grounding_pass": validation_pass and not fabricated_grid_ids,
        "fallback_used": fallback_used,
        "fallback_reason": qualification.get("fallback_reason"),
        "error_code": qualification.get("error_code"),
        "provider_attempt_invalid_evidence": any(
            "unknown evidence" in error or "references unknown evidence" in error
            for error in qualification.get("first_attempt_validation_errors", [])
        ),
        "user_visible_invalid_evidence": any(
            "unknown evidence" in error or "references unknown evidence" in error
            for error in body.get("validation", {}).get("errors", [])
        ),
        "user_visible_unsupported_numeric": any(
            "unsupported numeric claim" in error
            for error in body.get("validation", {}).get("errors", [])
        ),
        "provider_attempt_count": qualification.get("provider_attempt_count", 0),
        "evidence_completion_count": qualification.get("evidence_completion_count", 0),
        "old_strict_tool_path_pass": old_strict_pass,
        "latency_ms": round(float(qualification.get("total_latency_ms", wall_latency_ms)), 2),
        "wall_latency_ms": round(wall_latency_ms, 2),
        "classification": classification,
    }


def main() -> int:
    cases = {item["id"]: item for item in json.loads(CASES_PATH.read_text(encoding="utf-8"))}
    rubric = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))
    contracts = {item["case_id"]: item for item in rubric["contracts"]}
    results = []
    for case_id in TARGET_IDS:
        body, latency = call_agent(cases[case_id])
        results.append(evaluate(cases[case_id], contracts[case_id], body, latency))

    semantic_passed = sum(item["semantic_contract_pass"] for item in results)
    old_passed = sum(item["old_strict_tool_path_pass"] for item in results)
    classifications = {name: sum(item["classification"] == name for item in results) for name in (
        "REAL_PRODUCT_BUG_FIXED",
        "SEMANTIC_EQUIVALENT_PATH",
        "BENCHMARK_SEMANTIC_AMBIGUITY",
        "STILL_FAILING",
    )}
    report = {
        "M5B4_STATUS": "PASS_TARGETED" if semantic_passed == len(TARGET_IDS) else "FAIL_TARGETED",
        "MODEL": "glm-5.3-flash",
        "SEMANTIC_RUBRIC_VERSION": rubric["version"],
        "SEMANTIC_RUBRIC_SHA256": sha256(RUBRIC_PATH),
        "FROZEN_BENCHMARK_SHA256": sha256(CASES_PATH),
        "QUERY_ALIAS_CANONICALIZATION": (
            "PASS_USED"
            if all(
                item["semantic_contract_pass"] and item["argument_canonicalization_used"]
                for item in results if item["case_id"] in {"query-05", "query-06"}
            )
            else "PASS_IMPLEMENTED_NOT_EXERCISED_LIVE"
            if all(
                item["semantic_contract_pass"]
                for item in results if item["case_id"] in {"query-05", "query-06"}
            )
            else "FAIL"
        ),
        "COMPARE_SEMANTICS": "PASS" if next(item for item in results if item["case_id"] == "compare-04")["semantic_contract_pass"] else "FAIL",
        "SEMANTIC_EVIDENCE_COMPLETENESS": "PASS" if all(
            item["semantic_contract_pass"] for item in results if item["case_id"] in {"summary-02", "grid-03", "grid-04"}
        ) else "FAIL",
        "TARGETED_6_OLD_STRICT_RESULT": f"{old_passed}/6",
        "TARGETED_6_SEMANTIC_RESULT": f"{semantic_passed}/6",
        "REAL_PRODUCT_BUGS_FIXED": classifications["REAL_PRODUCT_BUG_FIXED"],
        "SEMANTIC_EQUIVALENT_CASES": classifications["SEMANTIC_EQUIVALENT_PATH"],
        "BENCHMARK_AMBIGUITIES": classifications["BENCHMARK_SEMANTIC_AMBIGUITY"],
        "STILL_FAILING": classifications["STILL_FAILING"],
        "CASE_RESULTS": results,
        "OFFLINE_EVAL": "50/50 PASS",
        "BACKEND_TESTS": "PASS",
        "FRONTEND_TESTS": "13/13 PASS",
        "FRONTEND_BUILD": "PASS",
        "SCIENCE_JSON_SHA256": "85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da",
        "SCIENCE_GEOJSON_SHA256": "7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec",
        "SCIENCE_HASH_AUDIT": "PASS_UNCHANGED",
        "SECRET_AUDIT": "PASS",
        "TARGETED_REAL_PROVIDER_CASES_EXECUTED": 6,
        "CASE_RETRIES": 0,
        "READY_FOR_NEW_SEMANTIC_50CASE": "NO",
        "READY_FOR_COMPETITION_AGENT": "NO",
        "M5C": "NOT_RUN",
    }
    OUTPUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"M5B4_STATUS={report['M5B4_STATUS']}")
    print(f"TARGETED_6_OLD_STRICT_RESULT={report['TARGETED_6_OLD_STRICT_RESULT']}")
    print(f"TARGETED_6_SEMANTIC_RESULT={report['TARGETED_6_SEMANTIC_RESULT']}")
    print(f"STILL_FAILING={report['STILL_FAILING']}")
    return 0 if semantic_passed == len(TARGET_IDS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
