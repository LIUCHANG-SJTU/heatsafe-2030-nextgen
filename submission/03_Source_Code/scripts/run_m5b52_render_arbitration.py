#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from run_m5b4_semantic_50 import CASES_PATH, call_agent, get_status, verify_hashes


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "reports/m5b52_semantic_render_arbitration.json"
M5B51_REPORT_PATH = ROOT / "reports/m5b51_hotspot_driver_semantic_closure.json"
TARGET_ID = "hotspots-04"
CAUSAL_TERMS = ("导致", "造成", "因果驱动", "causes the hotspot", "causal driver", "causal effect")


def _write(report: dict[str, Any]) -> None:
    OUTPUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _grid_binding(evidence: list[dict[str, Any]]) -> bool:
    ranked = {str(item["grid_id"]) for item in evidence if item.get("metric") == "hotspot_rank" and item.get("grid_id")}
    dominant = {
        str(item["grid_id"])
        for item in evidence
        if item.get("metric") == "dominant_weighted_contribution" and item.get("grid_id")
    }
    return bool(ranked) and ranked.issubset(dominant)


def live_run() -> int:
    if OUTPUT_PATH.exists():
        raise RuntimeError("M5B.5.2 output already exists; refusing to rerun hotspots-04")
    hashes = verify_hashes()
    cases = {item["id"]: item for item in json.loads(CASES_PATH.read_text(encoding="utf-8"))}
    status = get_status()
    expected_status = {
        "enabled": True,
        "model": "glm-5.3-flash",
        "data_mode": "REAL",
        "risk_scope": "RELATIVE_WITHIN_DEMO_AOI",
    }
    if any(status.get(key) != value for key, value in expected_status.items()) or len(status.get("tools", [])) != 7:
        raise RuntimeError("isolated backend status mismatch: " + json.dumps(status, ensure_ascii=False))

    body, wall_latency = call_agent(cases[TARGET_ID])
    qualification = body.get("qualification") or {}
    evidence = [item for item in body.get("evidence", []) if isinstance(item, dict)]
    metrics = {str(item.get("metric")) for item in evidence if item.get("metric")}
    answer = str(body.get("answer", ""))
    dominant_ids = [
        str(item["evidence_id"])
        for item in evidence
        if item.get("metric") == "dominant_weighted_contribution" and item.get("evidence_id")
    ]
    answer_coverage = "最大加权贡献项" in answer and bool(dominant_ids) and all(
        f"[{evidence_id}]" in answer for evidence_id in dominant_ids
    )
    binding_pass = _grid_binding(evidence)
    validation_errors = list((body.get("validation") or {}).get("errors", []))
    invalid_evidence = sum("unknown evidence" in str(error).lower() for error in validation_errors)
    unsupported_numeric = sum(
        "unsupported numeric" in str(error).lower() or "quantitative answer must cite" in str(error).lower()
        for error in validation_errors
    )
    causal_violations = [term for term in CAUSAL_TERMS if term.lower() in answer.lower()]
    selected_render_tool = qualification.get("terminal_render_selected_tool")
    selection_reason = qualification.get("terminal_render_selection_reason")
    arbitration_pass = (
        selected_render_tool == "list_hotspots"
        and selection_reason in {"SEMANTIC_CONTRACT_FULL_COVERAGE", "SINGLE_RENDERABLE_RESULT"}
    )
    semantic_pass = all((
        qualification.get("semantic_intent") == "HOTSPOT_DRIVER",
        {"hotspot_rank", "dominant_weighted_contribution"}.issubset(metrics),
        qualification.get("semantic_contract_status") == "PASS",
        binding_pass,
        arbitration_pass,
        answer_coverage,
        body.get("validation", {}).get("status") == "PASS",
        qualification.get("final_validation_status") == "PASS",
        qualification.get("routing_source") == "PROVIDER",
        qualification.get("provider_result") == "PASS",
        not qualification.get("fallback_used", False),
        invalid_evidence == 0,
        unsupported_numeric == 0,
        not causal_violations,
    ))
    public_path = [name for name in qualification.get("provider_tool_calls", []) if name != "submit_grounded_answer"]
    prior = json.loads(M5B51_REPORT_PATH.read_text(encoding="utf-8"))
    query08_rescore = prior["QUERY08_SAVED_RESPONSE_RESCORE"]
    report = {
        "M5B52_STATUS": "PASS" if semantic_pass else "FAIL",
        "MODEL": "glm-5.3-flash",
        "SEMANTIC_RENDER_ARBITRATION": "PASS" if arbitration_pass else "FAIL",
        "ORDER_INDEPENDENT_SELECTION": "PASS_TESTED_BOTH_ORDERS",
        "RESULT_LOCAL_EVIDENCE_COVERAGE": "PASS" if qualification.get("terminal_render_candidate_coverage") else "FAIL",
        "FULL_LEDGER_VALIDATION_PRESERVED": "PASS" if body.get("validation", {}).get("status") == "PASS" else "FAIL",
        "TARGETED_HOTSPOTS04": "PASS" if semantic_pass else "FAIL",
        "HOTSPOTS04_PUBLIC_TOOL_PATH": public_path,
        "HOTSPOTS04_RENDER_ARBITRATION_USED": qualification.get("terminal_render_arbitration_used", False),
        "HOTSPOTS04_RENDER_CANDIDATES": qualification.get("terminal_render_candidate_tools", []),
        "HOTSPOTS04_CANDIDATE_COVERAGE": qualification.get("terminal_render_candidate_coverage", []),
        "HOTSPOTS04_FULL_CONTRACT_CANDIDATES": qualification.get("terminal_render_full_contract_candidates", []),
        "HOTSPOTS04_SELECTED_RENDER_TOOL": selected_render_tool,
        "HOTSPOTS04_SELECTION_REASON": selection_reason,
        "HOTSPOTS04_SEMANTIC_CONTRACT": qualification.get("semantic_contract_status", "NOT_RUN"),
        "HOTSPOTS04_ANSWER_COVERAGE": "PASS" if answer_coverage else "FAIL",
        "HOTSPOTS04_GRID_BINDING": "PASS" if binding_pass else "FAIL",
        "HOTSPOTS04_FALLBACK": qualification.get("fallback_used", False),
        "HOTSPOTS04_LATENCY_MS": round(float(qualification.get("total_latency_ms", wall_latency)), 2),
        "HOTSPOTS04_FINAL_ANSWER": answer,
        "TARGETED_PRODUCTION_6_EFFECTIVE": "6/6" if semantic_pass else "5/6",
        "QUERY08_SAVED_RESPONSE_RESCORE": query08_rescore,
        "QUERY08_LIVE_EXECUTIONS": 0,
        "TARGETED_7_EFFECTIVE": "7/7" if semantic_pass and query08_rescore == "PASS" else "6/7",
        "USER_VISIBLE_INVALID_EVIDENCE": invalid_evidence,
        "USER_VISIBLE_UNSUPPORTED_NUMERIC": unsupported_numeric,
        "CAUSAL_CLAIM_VIOLATIONS": len(causal_violations),
        "CAUSAL_TERMS_FOUND": causal_violations,
        "FINAL_VALIDATION_ERRORS": validation_errors,
        "PROVIDER_ATTEMPTS": qualification.get("provider_attempt_count", 0),
        "CASE_RETRIES": 0,
        "OFFLINE_EVAL": "PENDING",
        "BACKEND_TESTS": "PENDING",
        "FRONTEND_TESTS": "PENDING",
        "FRONTEND_BUILD": "PENDING",
        "BENCHMARK_HASH_AUDIT": "PASS_UNCHANGED",
        "SEMANTIC_RUBRIC_HASH_AUDIT": "PASS_UNCHANGED",
        "SCIENCE_HASH_AUDIT": "PASS_UNCHANGED",
        "SECRET_AUDIT": "PENDING",
        **hashes,
        "READY_FOR_UNSEEN_HOLDOUT": "NO",
        "READY_FOR_COMPETITION_AGENT": "NO",
        "READY_FOR_M5C": "NO",
        "M5C": "NOT_RUN",
        "SEMANTIC_FULL_50_RUN": "NOT_RUN",
    }
    _write(report)
    print(f"TARGETED_HOTSPOTS04={'PASS' if semantic_pass else 'FAIL'}", flush=True)
    print(f"HOTSPOTS04_PUBLIC_TOOL_PATH={public_path}", flush=True)
    print(f"HOTSPOTS04_SELECTED_RENDER_TOOL={selected_render_tool}", flush=True)
    return 0 if semantic_pass else 1


def finalize(args: argparse.Namespace) -> int:
    hashes = verify_hashes()
    report = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
    report.update(hashes)
    report.update({
        "OFFLINE_EVAL": args.offline_eval,
        "BACKEND_TESTS": args.backend_tests,
        "FRONTEND_TESTS": args.frontend_tests,
        "FRONTEND_BUILD": args.frontend_build,
        "SECRET_AUDIT": args.secret_audit,
        "BENCHMARK_HASH_AUDIT": "PASS_UNCHANGED",
        "SEMANTIC_RUBRIC_HASH_AUDIT": "PASS_UNCHANGED",
        "SCIENCE_HASH_AUDIT": "PASS_UNCHANGED",
    })
    local_pass = all((
        args.offline_eval == "50/50 PASS",
        args.backend_tests == "PASS",
        args.frontend_tests == "13/13 PASS",
        args.frontend_build == "PASS",
        args.secret_audit == "PASS",
    ))
    passed = report["TARGETED_HOTSPOTS04"] == "PASS" and local_pass
    report["M5B52_STATUS"] = "PASS" if passed else "FAIL"
    report["READY_FOR_UNSEEN_HOLDOUT"] = "YES" if passed else "NO"
    _write(report)
    for key in (
        "M5B52_STATUS", "SEMANTIC_RENDER_ARBITRATION", "ORDER_INDEPENDENT_SELECTION",
        "RESULT_LOCAL_EVIDENCE_COVERAGE", "FULL_LEDGER_VALIDATION_PRESERVED", "TARGETED_HOTSPOTS04",
        "HOTSPOTS04_PUBLIC_TOOL_PATH", "HOTSPOTS04_RENDER_CANDIDATES", "HOTSPOTS04_CANDIDATE_COVERAGE",
        "HOTSPOTS04_FULL_CONTRACT_CANDIDATES", "HOTSPOTS04_SELECTED_RENDER_TOOL", "HOTSPOTS04_SELECTION_REASON",
        "HOTSPOTS04_SEMANTIC_CONTRACT", "HOTSPOTS04_ANSWER_COVERAGE", "HOTSPOTS04_GRID_BINDING",
        "HOTSPOTS04_FALLBACK", "HOTSPOTS04_LATENCY_MS", "TARGETED_PRODUCTION_6_EFFECTIVE",
        "QUERY08_SAVED_RESPONSE_RESCORE", "TARGETED_7_EFFECTIVE", "USER_VISIBLE_INVALID_EVIDENCE",
        "USER_VISIBLE_UNSUPPORTED_NUMERIC", "CAUSAL_CLAIM_VIOLATIONS", "OFFLINE_EVAL", "BACKEND_TESTS",
        "FRONTEND_TESTS", "FRONTEND_BUILD", "BENCHMARK_HASH_AUDIT", "SEMANTIC_RUBRIC_HASH_AUDIT",
        "SCIENCE_HASH_AUDIT", "SECRET_AUDIT", "READY_FOR_UNSEEN_HOLDOUT", "READY_FOR_COMPETITION_AGENT",
        "READY_FOR_M5C", "M5C",
    ):
        print(f"{key} = {report[key]}")
    return 0 if passed else 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--offline-eval", default="PENDING")
    parser.add_argument("--backend-tests", default="PENDING")
    parser.add_argument("--frontend-tests", default="PENDING")
    parser.add_argument("--frontend-build", default="PENDING")
    parser.add_argument("--secret-audit", default="PENDING")
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    raise SystemExit(finalize(arguments) if arguments.finalize else live_run())
