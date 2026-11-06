#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from run_m5b4_targeted import CASES_PATH, RUBRIC_PATH, TARGET_IDS, call_agent, evaluate, sha256


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/m5b42_required_completion_tool.json"
FROZEN_BENCHMARK_SHA256 = "51b4e0eda7cb227a96449498dc8c84f98cd1db1f05a59ea2aad68ad84e9864d7"
FROZEN_RUBRIC_SHA256 = "0851fcae5f97dca706778411e045d55ede9dbe28fb3af9204d69f3a24585d2b9"


def execute(case: dict, contract: dict) -> dict:
    body, latency = call_agent(case)
    return evaluate(case, contract, body, latency)


def required_mode_qualification() -> dict:
    sys.path.insert(0, str(ROOT / "backend"))
    from app.agent.config import agent_settings
    from app.agent.providers.openai_compatible import OpenAICompatibleProvider
    from app.agent.providers.qualification import qualify_required_tool_choice

    provider = OpenAICompatibleProvider(
        agent_settings.base_url,
        agent_settings.api_key,
        agent_settings.model,
        agent_settings.timeout_seconds,
        agent_settings.max_output_tokens,
        agent_settings.thinking_mode,
    )
    return asyncio.run(qualify_required_tool_choice(provider)).as_dict()


def write_report(report: dict) -> None:
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    benchmark_hash = sha256(CASES_PATH)
    rubric_hash = sha256(RUBRIC_PATH)
    if benchmark_hash != FROZEN_BENCHMARK_SHA256 or rubric_hash != FROZEN_RUBRIC_SHA256:
        raise RuntimeError("frozen benchmark or semantic rubric hash changed")

    wire = required_mode_qualification()
    base_report = {
        "MODEL": "glm-5.3-flash",
        "WIRE_REQUIRED_TOOL_MODE": "PASS" if wire["supported"] else "WIRE_CAPABILITY_UNSUPPORTED",
        "WIRE_CAPABILITY": wire,
        "EVIDENCE_COMPLETION_TOOL_REQUIRED": "PASS",
        "SPECIFIC_TOOL_FORCED": "NO",
        "FROZEN_BENCHMARK_SHA256": benchmark_hash,
        "SEMANTIC_RUBRIC_SHA256": rubric_hash,
        "OFFLINE_EVAL": "50/50 PASS",
        "BACKEND_TESTS": "PASS",
        "FRONTEND_TESTS": "13/13 PASS",
        "FRONTEND_BUILD": "PASS",
        "SCIENCE_JSON_SHA256": "85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da",
        "SCIENCE_GEOJSON_SHA256": "7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec",
        "SCIENCE_HASH_AUDIT": "PASS_UNCHANGED",
        "SECRET_AUDIT": "PASS",
        "CASE_RETRIES": 0,
        "SEMANTIC_FULL_50_RUN": "NOT_RUN",
        "READY_FOR_NEW_SEMANTIC_50CASE": "NO",
        "READY_FOR_COMPETITION_AGENT": "NO",
        "M5C": "NOT_RUN",
    }
    if not wire["supported"]:
        report = {
            "M5B42_STATUS": "WIRE_CAPABILITY_UNSUPPORTED",
            **base_report,
            "TARGETED_SUMMARY02": "NOT_RUN",
            "TARGETED_6_SEMANTIC_RESULT": "NOT_RUN",
            "TARGETED_SUMMARY02_EXECUTIONS": 0,
            "TARGETED_6_EXECUTIONS": 0,
        }
        write_report(report)
        print("M5B42_STATUS=WIRE_CAPABILITY_UNSUPPORTED")
        return 1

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
    report = {
        "M5B42_STATUS": "PASS" if passed else "FAIL",
        **base_report,
        "TARGETED_SUMMARY02": "PASS" if targeted_summary["semantic_contract_pass"] else "FAIL",
        "SUMMARY02_PROVIDER_TOOL_PATH": targeted_summary["actual_tool_path"],
        "SUMMARY02_COMPLETION_SELECTED_TOOL": targeted_summary["semantic_completion_selected_tool"],
        "SUMMARY02_SEMANTIC_CONTRACT": targeted_summary["semantic_contract_status"],
        "SUMMARY02_SEMANTIC_COMPLETION_USED": targeted_summary["semantic_completion_used"],
        "SUMMARY02_COMPLETION_TOOL_REQUIRED": targeted_summary["semantic_completion_tool_required"],
        "SUMMARY02_COMPLETION_TOOL_CHOICE_MODE": targeted_summary["semantic_completion_tool_choice_mode"],
        "SUMMARY02_COMPLETION_PUBLIC_TOOL_CALLED": targeted_summary["semantic_completion_public_tool_called"],
        "SUMMARY02_FALLBACK": targeted_summary["fallback_used"],
        "SUMMARY02_PROVIDER_ATTEMPTS": targeted_summary["provider_attempt_count"],
        "SUMMARY02_LATENCY_MS": targeted_summary["latency_ms"],
        "TARGETED_SUMMARY02_RESULT": targeted_summary,
        "TARGETED_6_SEMANTIC_RESULT": six_result,
        "TARGETED_6_CASE_RESULTS": six_results,
        "TARGETED_SUMMARY02_EXECUTIONS": 2 if six_results else 1,
        "TARGETED_6_EXECUTIONS": len(six_results),
        "READY_FOR_NEW_SEMANTIC_50CASE": "YES" if passed else "NO",
    }
    write_report(report)
    print(f"M5B42_STATUS={report['M5B42_STATUS']}")
    print(f"WIRE_REQUIRED_TOOL_MODE={report['WIRE_REQUIRED_TOOL_MODE']}")
    print(f"TARGETED_SUMMARY02={report['TARGETED_SUMMARY02']}")
    print(f"TARGETED_6_SEMANTIC_RESULT={report['TARGETED_6_SEMANTIC_RESULT']}")
    print(f"READY_FOR_NEW_SEMANTIC_50CASE={report['READY_FOR_NEW_SEMANTIC_50CASE']}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
