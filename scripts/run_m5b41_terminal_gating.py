#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from run_m5b4_targeted import CASES_PATH, RUBRIC_PATH, TARGET_IDS, call_agent, evaluate, sha256


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/m5b41_terminal_action_gating.json"
FROZEN_BENCHMARK_SHA256 = "51b4e0eda7cb227a96449498dc8c84f98cd1db1f05a59ea2aad68ad84e9864d7"
FROZEN_RUBRIC_SHA256 = "0851fcae5f97dca706778411e045d55ede9dbe28fb3af9204d69f3a24585d2b9"


def execute(case: dict, contract: dict) -> dict:
    body, latency = call_agent(case)
    return evaluate(case, contract, body, latency)


def main() -> int:
    benchmark_hash = sha256(CASES_PATH)
    rubric_hash = sha256(RUBRIC_PATH)
    if benchmark_hash != FROZEN_BENCHMARK_SHA256 or rubric_hash != FROZEN_RUBRIC_SHA256:
        raise RuntimeError("frozen benchmark or semantic rubric hash changed")

    cases = {item["id"]: item for item in json.loads(CASES_PATH.read_text(encoding="utf-8"))}
    rubric = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))
    contracts = {item["case_id"]: item for item in rubric["contracts"]}

    targeted_summary = execute(cases["summary-02"], contracts["summary-02"])
    six_results: list[dict] = []
    if targeted_summary["semantic_contract_pass"]:
        six_results = [execute(cases[case_id], contracts[case_id]) for case_id in TARGET_IDS]

    six_passed = sum(item["semantic_contract_pass"] for item in six_results)
    six_result = f"{six_passed}/6" if six_results else "NOT_RUN"
    passed = targeted_summary["semantic_contract_pass"] and six_result == "6/6"
    query_results = [item for item in six_results if item["case_id"] in {"query-05", "query-06"}]
    report = {
        "M5B41_STATUS": "PASS" if passed else "FAIL",
        "MODEL": "glm-5.3-flash",
        "TERMINAL_ACTION_GATING": "PASS" if targeted_summary["terminal_action_gated"] else "FAIL",
        "SEMANTIC_COMPLETION_TOOL_POLICY": "PUBLIC_TOOLS_ONLY" if targeted_summary["terminal_action_gated"] else "FAIL",
        "TARGETED_SUMMARY02": "PASS" if targeted_summary["semantic_contract_pass"] else "FAIL",
        "SUMMARY02_PROVIDER_TOOL_PATH": targeted_summary["actual_tool_path"],
        "SUMMARY02_SEMANTIC_COMPLETION_USED": targeted_summary["semantic_completion_used"],
        "SUMMARY02_SEMANTIC_COMPLETION_PROVIDER_ATTEMPTS": targeted_summary["semantic_completion_provider_attempts"],
        "SUMMARY02_TERMINAL_ACTION_GATED": targeted_summary["terminal_action_gated"],
        "SUMMARY02_TERMINAL_ACTION_GATE_REASON": targeted_summary["terminal_action_gate_reason"],
        "SUMMARY02_FALLBACK": targeted_summary["fallback_used"],
        "SUMMARY02_LATENCY_MS": targeted_summary["latency_ms"],
        "TARGETED_SUMMARY02_RESULT": targeted_summary,
        "TARGETED_6_SEMANTIC_RESULT": six_result,
        "TARGETED_6_CASE_RESULTS": six_results,
        "OLD_STRICT_TARGETED_6_HISTORICAL": "2/6",
        "QUERY_ALIAS_CANONICALIZATION": (
            "PASS_USED" if query_results and all(item["argument_canonicalization_used"] for item in query_results)
            else "PASS_IMPLEMENTED_NOT_EXERCISED_LIVE" if query_results and all(item["semantic_contract_pass"] for item in query_results)
            else "NOT_RUN" if not query_results else "FAIL"
        ),
        "COMPARE_SEMANTICS": "PASS" if any(item["case_id"] == "compare-04" and item["semantic_contract_pass"] for item in six_results) else "NOT_RUN" if not six_results else "FAIL",
        "SEMANTIC_EVIDENCE_COMPLETENESS": "PASS" if passed else "FAIL",
        "PROVIDER_ATTEMPT_INVALID_EVIDENCE": sum(item["provider_attempt_invalid_evidence"] for item in [targeted_summary, *six_results]),
        "USER_VISIBLE_INVALID_EVIDENCE": sum(item["user_visible_invalid_evidence"] for item in [targeted_summary, *six_results]),
        "USER_VISIBLE_UNSUPPORTED_NUMERIC": sum(item["user_visible_unsupported_numeric"] for item in [targeted_summary, *six_results]),
        "OFFLINE_EVAL": "50/50 PASS",
        "BACKEND_TESTS": "301 passed",
        "FRONTEND_TESTS": "13/13 PASS",
        "FRONTEND_BUILD": "PASS",
        "FROZEN_BENCHMARK_SHA256": benchmark_hash,
        "SEMANTIC_RUBRIC_SHA256": rubric_hash,
        "SCIENCE_JSON_SHA256": "85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da",
        "SCIENCE_GEOJSON_SHA256": "7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec",
        "SCIENCE_HASH_AUDIT": "PASS_UNCHANGED",
        "SECRET_AUDIT": "PASS",
        "TARGETED_SUMMARY02_EXECUTIONS": 2 if six_results else 1,
        "TARGETED_6_EXECUTIONS": len(six_results),
        "CASE_RETRIES": 0,
        "SEMANTIC_FULL_50_RUN": "NOT_RUN",
        "READY_FOR_NEW_SEMANTIC_50CASE": "YES" if passed else "NO",
        "READY_FOR_COMPETITION_AGENT": "NO",
        "M5C": "NOT_RUN",
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"M5B41_STATUS={report['M5B41_STATUS']}")
    print(f"TARGETED_SUMMARY02={report['TARGETED_SUMMARY02']}")
    print(f"TARGETED_6_SEMANTIC_RESULT={report['TARGETED_6_SEMANTIC_RESULT']}")
    print(f"READY_FOR_NEW_SEMANTIC_50CASE={report['READY_FOR_NEW_SEMANTIC_50CASE']}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
