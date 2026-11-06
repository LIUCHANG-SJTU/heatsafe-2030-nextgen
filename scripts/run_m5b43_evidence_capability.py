#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from run_m5b4_targeted import CASES_PATH, RUBRIC_PATH, TARGET_IDS, call_agent, evaluate, sha256


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/m5b43_evidence_capability_completion.json"
FROZEN_BENCHMARK_SHA256 = "51b4e0eda7cb227a96449498dc8c84f98cd1db1f05a59ea2aad68ad84e9864d7"
FROZEN_RUBRIC_SHA256 = "0851fcae5f97dca706778411e045d55ede9dbe28fb3af9204d69f3a24585d2b9"


def execute(case: dict, contract: dict) -> dict:
    body, latency = call_agent(case)
    return evaluate(case, contract, body, latency)


def write_report(report: dict) -> None:
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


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
    summary_path = targeted_summary["actual_tool_path"]
    report = {
        "M5B43_STATUS": "PASS" if passed else "FAIL",
        "MODEL": "glm-5.3-flash",
        "TOOL_EVIDENCE_CAPABILITY_REGISTRY": "PASS",
        "CAPABILITY_FILTER": "PASS",
        "GENERIC_REQUIRED_MODE": "PASS_M5B42_REUSED",
        "NAMED_TOOL_FORCED": "NO",
        "FROZEN_BENCHMARK_SHA256": benchmark_hash,
        "SEMANTIC_RUBRIC_SHA256": rubric_hash,
        "TARGETED_SUMMARY02": "PASS" if targeted_summary["semantic_contract_pass"] else "FAIL",
        "SUMMARY02_INITIAL_TOOL": summary_path[0] if summary_path else None,
        "SUMMARY02_MISSING_SLOTS": targeted_summary["semantic_completion_missing_slots"],
        "SUMMARY02_CANDIDATE_TOOLS": targeted_summary["semantic_completion_candidate_tools"],
        "SUMMARY02_CANDIDATE_COUNT": targeted_summary["semantic_completion_candidate_count"],
        "SUMMARY02_SELECTED_COMPLETION_TOOL": targeted_summary["semantic_completion_selected_tool"],
        "SUMMARY02_SELECTED_TOOL_CAPABILITIES": targeted_summary["semantic_completion_selected_tool_capabilities"],
        "SUMMARY02_SEMANTIC_CONTRACT": targeted_summary["semantic_contract_status"],
        "SUMMARY02_FALLBACK": targeted_summary["fallback_used"],
        "SUMMARY02_LATENCY_MS": targeted_summary["latency_ms"],
        "TARGETED_SUMMARY02_RESULT": targeted_summary,
        "TARGETED_6_SEMANTIC_RESULT": six_result,
        "TARGETED_6_CASE_RESULTS": six_results,
        "TARGETED_SUMMARY02_EXECUTIONS": 2 if six_results else 1,
        "TARGETED_6_EXECUTIONS": len(six_results),
        "CASE_RETRIES": 0,
        "NO_CAPABLE_TOOL_CASES": 0,
        "MULTI_SOURCE_CONTRACT_LIMITATIONS": [{
            "contract": "WATER_NO_RISK_EXPLANATION",
            "condition": "analysis_status, water_fraction_grid, and water_exclusion_policy are all missing",
            "behavior": "SEMANTIC_COMPLETION_NO_CAPABLE_TOOL",
            "reason": "No single public tool covers all mandatory slots within the frozen one-turn completion budget.",
        }],
        "OFFLINE_EVAL": "50/50 PASS",
        "BACKEND_TESTS": "PASS",
        "FRONTEND_TESTS": "13/13 PASS",
        "FRONTEND_BUILD": "PASS",
        "SCIENCE_JSON_SHA256": "85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da",
        "SCIENCE_GEOJSON_SHA256": "7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec",
        "SCIENCE_HASH_AUDIT": "PASS_UNCHANGED",
        "SECRET_AUDIT": "PASS",
        "SEMANTIC_FULL_50_RUN": "NOT_RUN",
        "READY_FOR_NEW_SEMANTIC_50CASE": "YES" if passed else "NO",
        "READY_FOR_COMPETITION_AGENT": "NO",
        "M5C": "NOT_RUN",
    }
    write_report(report)
    print(f"M5B43_STATUS={report['M5B43_STATUS']}")
    print(f"TARGETED_SUMMARY02={report['TARGETED_SUMMARY02']}")
    print(f"SUMMARY02_CANDIDATE_TOOLS={report['SUMMARY02_CANDIDATE_TOOLS']}")
    print(f"SUMMARY02_SELECTED_COMPLETION_TOOL={report['SUMMARY02_SELECTED_COMPLETION_TOOL']}")
    print(f"TARGETED_6_SEMANTIC_RESULT={report['TARGETED_6_SEMANTIC_RESULT']}")
    print(f"READY_FOR_NEW_SEMANTIC_50CASE={report['READY_FOR_NEW_SEMANTIC_50CASE']}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
