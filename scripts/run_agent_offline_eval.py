from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.query_service import HeatSafeQueryService
from app.agent.schemas import AgentQueryRequest
from app.services.demo_repository import DemoRepository


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "backend/tests/agent/evals/cases.json"
OUTPUT = ROOT / "reports/m5b1_offline_eval.json"


async def run() -> dict:
    repository = DemoRepository(ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.json")
    agent = GroundedAgent(HeatSafeQueryService(repository))
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    results = []
    for case in cases:
        request = AgentQueryRequest.model_validate({"messages": [{"role": "user", "content": case["user_message"]}], "context": case.get("context", {})})
        response = await agent.answer(request)
        actual = [trace.tool_name for trace in response.tool_trace]
        expected = case.get("expected_tools", [])
        guard_case = case["category"] in {"SCENARIO", "INJECTION"}
        tool_match = all(tool in actual for tool in expected) and (not guard_case or not actual)
        answer_lower = response.answer.lower()
        forbidden_found = [term for term in case.get("forbidden_claims", []) if term.lower() in answer_lower]
        scope_pass = not forbidden_found and response.validation.status == "PASS"
        passed = tool_match and scope_pass
        results.append({"id": case["id"], "category": case["category"], "expected_tools": expected, "actual_tools": actual, "tool_match": tool_match, "validation": response.validation.model_dump(), "answer_mode": response.answer_mode, "evidence_count": len(response.evidence), "scope_pass": scope_pass, "passed": passed})
    by_category = {}
    for item in results:
        bucket = by_category.setdefault(item["category"], {"executed": 0, "passed": 0, "failed": 0})
        bucket["executed"] += 1
        bucket["passed"] += int(item["passed"])
        bucket["failed"] += int(not item["passed"])
    report = {"defined": len(cases), "executed": len(results), "passed": sum(item["passed"] for item in results), "failed": sum(not item["passed"] for item in results), "category_breakdown": by_category, "cases": results}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    report = asyncio.run(run())
    print(f"OFFLINE_EVAL_DEFINED={report['defined']}")
    print(f"OFFLINE_EVAL_EXECUTED={report['executed']}")
    print(f"OFFLINE_EVAL_PASSED={report['passed']}")
    print(f"OFFLINE_EVAL_FAILED={report['failed']}")
