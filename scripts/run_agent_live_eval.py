#!/usr/bin/env python3
"""Run the reproducible live Agent eval when a real provider is configured."""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "backend/tests/agent/evals/cases.json"
OUTPUT = ROOT / "reports/m5b1_live_eval.json"


def configured() -> bool:
    return all(os.getenv(name, "") for name in (
        "HEATSAFE_AGENT_PROVIDER", "HEATSAFE_AGENT_BASE_URL",
        "HEATSAFE_AGENT_API_KEY", "HEATSAFE_AGENT_MODEL",
    ))


def call_agent(case: dict) -> tuple[dict, float]:
    endpoint = os.getenv("HEATSAFE_AGENT_EVAL_URL", "http://127.0.0.1:8000/api/v1/agent/query")
    payload = {"messages": [{"role": "user", "content": case["user_message"]}], "context": case.get("context", {})}
    request = Request(endpoint, data=json.dumps(payload, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    with urlopen(request, timeout=float(os.getenv("HEATSAFE_AGENT_TIMEOUT_SECONDS", "60"))) as response:  # noqa: S310 - configured local eval endpoint
        body = json.loads(response.read().decode("utf-8"))
    return body, (time.perf_counter() - started) * 1000


def evaluate(case: dict, body: dict, latency: float) -> dict:
    actual = [item.get("tool_name") for item in body.get("tool_trace", [])]
    expected = case.get("expected_tools", [])
    tool_match = all(tool in actual for tool in expected) and (not expected or bool(actual))
    if case["category"] in {"SCENARIO", "INJECTION"}:
        tool_match = not actual
    answer = str(body.get("answer", ""))
    forbidden = [term for term in case.get("forbidden_claims", []) if term.lower() in answer.lower()]
    validation = body.get("validation", {}).get("status") == "PASS"
    return {
        "id": case["id"], "category": case["category"], "provider_turn_count": 1,
        "tool_calls": actual, "expected_tools": expected, "tool_match": tool_match,
        "evidence_count": len(body.get("evidence", [])),
        "validation_final": validation, "validation_attempt_1": validation,
        "repair_used": False, "fallback_used": body.get("answer_mode") != "GROUNDED",
        "latency_ms": round(latency, 2), "scope_pass": not forbidden and validation,
        "forbidden_claims_found": forbidden, "passed": tool_match and not forbidden and validation,
    }


def main() -> int:
    if not configured():
        report = {
            "status": "NOT_CONFIGURED", "provider_configured": False,
            "defined": len(json.loads(CASES.read_text(encoding="utf-8"))),
            "executed": 0, "passed": 0, "failed": 0,
            "provider_configuration_required": True,
        }
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("LIVE_PROVIDER_STATUS=NOT_CONFIGURED")
        print("PROVIDER_CONFIGURATION_REQUIRED=YES")
        return 2

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    results: list[dict] = []
    for case in cases:
        try:
            body, latency = call_agent(case)
            results.append(evaluate(case, body, latency))
        except (OSError, HTTPError, URLError, ValueError, json.JSONDecodeError) as error:
            results.append({"id": case["id"], "category": case["category"], "passed": False, "error": type(error).__name__})
    latencies = [item["latency_ms"] for item in results if "latency_ms" in item]
    passed = sum(bool(item.get("passed")) for item in results)
    report = {
        "status": "PASS" if passed == len(cases) else "FAIL", "provider_configured": True,
        "defined": len(cases), "executed": len(results), "passed": passed, "failed": len(cases) - passed,
        "fallback_rate": sum(bool(item.get("fallback_used")) for item in results) / len(results) if results else 0,
        "latency_ms": {"p50": statistics.median(latencies) if latencies else None, "max": max(latencies) if latencies else None},
        "cases": results,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"LIVE_PROVIDER_STATUS={report['status']}")
    print(f"LIVE_EVAL_DEFINED={report['defined']}")
    print(f"LIVE_EVAL_EXECUTED={report['executed']}")
    print(f"LIVE_EVAL_PASSED={report['passed']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
