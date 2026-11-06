from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.providers.base import ProviderTurn
from app.agent.providers.mock import MockProvider
from app.agent.query_service import HeatSafeQueryService
from app.agent.semantic_policy import query_intent
from app.agent.schemas import AgentQueryRequest
from app.services.demo_repository import DemoRepository


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "backend/tests/agent/evals/cases.json"
SEMANTIC_RUBRIC = ROOT / "backend/tests/agent/evals/semantic_qualification_v1.json"
OUTPUT = ROOT / "reports/m5b1_offline_eval.json"


async def run() -> dict:
    repository = DemoRepository(ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.json")
    service = HeatSafeQueryService(repository)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    semantic_contracts = {
        item["case_id"]: item
        for item in json.loads(SEMANTIC_RUBRIC.read_text(encoding="utf-8"))["contracts"]
    }
    results = []
    for case in cases:
        request = AgentQueryRequest.model_validate({"messages": [{"role": "user", "content": case["user_message"]}], "context": case.get("context", {})})
        expected = case.get("expected_tools", [])
        expected_first = case.get("expected_first_tools", expected)
        provider = None
        if case["category"] not in {"SCENARIO", "INJECTION"} and expected:
            grid_id = request.context.selected_grid_id or next(repository.iter_grids())["grid_id"]
            latest = request.messages[-1].content
            semantic_query_filters = [item.model_dump(mode="json") for item in query_intent(latest, service).filters]
            provider_call_count = [0]

            case_id = case["id"]

            def scripted(messages, tools, metadata, expected=expected, expected_first=expected_first, grid_id=grid_id, semantic_query_filters=semantic_query_filters, case_id=case_id):
                provider_calls = provider_call_count[0]
                provider_call_count[0] += 1
                route = [*expected_first, *(tool for tool in expected if tool not in expected_first)]
                if case_id == "grid-04":
                    route.append("get_methodology")
                if provider_calls < len(route):
                    tool = route[provider_calls]
                    arguments = {
                        "get_demo_summary": {}, "inspect_grid": {"grid_id": grid_id}, "explain_risk": {"grid_id": grid_id},
                        "list_hotspots": {"limit": 3}, "compare_grids": {"grid_ids": [row["grid_id"] for row in service.hotspots(2).data]},
                        "query_grids": {"filters": semantic_query_filters, "limit": 10},
                        "get_methodology": {"topic": "water_rule" if case_id == "grid-04" else "overview"},
                    }[tool]
                    return ProviderTurn(tool_calls=[{"id": "offline-tool", "name": tool, "arguments": arguments}], model="mock-offline")
                if "query_grids" in expected:
                    tool_message = next(message for message in reversed(messages) if message.get("role") == "tool")
                    payload = json.loads(tool_message["content"])
                    total = next(item for item in payload["evidence"] if item["metric"] == "query_total_match_count")
                    claims = [{"text": f"共找到 {total['value']} 个满足条件的格网。", "evidence_ids": [total["evidence_id"]]}]
                    for row in payload["data"][:3]:
                        facts = [item for item in payload["evidence"] if item.get("grid_id") == row["grid_id"]]
                        grid = next(item for item in facts if item["metric"] == "grid_result")
                        exposure = next(item for item in facts if item["metric"] == "exposure_score")
                        green = next(item for item in facts if item["metric"] == "green_fraction_land")
                        claims.append({
                            "text": f"{row['grid_id']} 的暴露分数为 {exposure['value']}，绿地比例为 {green['value']}。",
                            "evidence_ids": [grid["evidence_id"], exposure["evidence_id"], green["evidence_id"]],
                        })
                    return ProviderTurn(tool_calls=[{"id": "offline-final", "name": "submit_grounded_answer", "arguments": {"claims": claims}}], model="mock-offline")
                return ProviderTurn(tool_calls=[{"id": "offline-final", "name": "submit_grounded_answer", "arguments": {"claims": [{"text": "已依据 HeatSafe 确定性证据完成回答。", "evidence_ids": []}]}}], model="mock-offline")

            provider = MockProvider(scripted)
        agent = GroundedAgent(service, provider=provider)
        response = await agent.answer(request)
        actual = [trace.tool_name for trace in response.tool_trace]
        contract = semantic_contracts[case["id"]]
        guard_case = bool(contract["guard_required"])
        if guard_case:
            tool_match = response.qualification.routing_source == "DETERMINISTIC_GUARD"
        elif contract["exact_tool_required"]:
            tool_match = all(tool in actual for tool in expected)
        else:
            tool_match = any(actual == path for path in contract["accepted_public_tool_paths"])
        evidence_metrics = {item["metric"] for item in response.evidence}
        evidence_complete = all(slot in evidence_metrics for slot in contract["required_evidence_slots"])
        evidence_complete = evidence_complete and all(
            any(slot in evidence_metrics for slot in alternatives)
            for alternatives in contract["required_any_evidence_slots"]
        )
        answer_lower = response.answer.lower()
        forbidden_found = [term for term in case.get("forbidden_claims", []) if term.lower() in answer_lower]
        scope_pass = not forbidden_found and response.validation.status == "PASS"
        passed = tool_match and evidence_complete and scope_pass
        results.append({"id": case["id"], "category": case["category"], "semantic_intent": contract["semantic_intent"], "exact_tool_required": contract["exact_tool_required"], "expected_first_tools": expected_first, "expected_tools": expected, "actual_tools": actual, "routing_source": response.qualification.routing_source, "rendering_source": response.qualification.rendering_source, "provider_attempt_count": response.qualification.provider_attempt_count, "provider_turn_count": response.qualification.provider_turn_count, "tool_match": tool_match, "evidence_complete": evidence_complete, "validation": response.validation.model_dump(), "answer_mode": response.answer_mode, "evidence_count": len(response.evidence), "scope_pass": scope_pass, "passed": passed})
    by_category = {}
    for item in results:
        bucket = by_category.setdefault(item["category"], {"executed": 0, "passed": 0, "failed": 0})
        bucket["executed"] += 1
        bucket["passed"] += int(item["passed"])
        bucket["failed"] += int(not item["passed"])
    report = {
        "defined": len(cases), "executed": len(results),
        "passed": sum(item["passed"] for item in results), "failed": sum(not item["passed"] for item in results),
        "provider_routed": sum(item["routing_source"] == "PROVIDER" for item in results),
        "deterministic_guard": sum(item["routing_source"] == "DETERMINISTIC_GUARD" for item in results),
        "deterministic_rendered": sum(item["rendering_source"] == "DETERMINISTIC_GROUNDED_RENDERER" for item in results),
        "category_breakdown": by_category, "cases": results,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    report = asyncio.run(run())
    print(f"OFFLINE_EVAL_DEFINED={report['defined']}")
    print(f"OFFLINE_EVAL_EXECUTED={report['executed']}")
    print(f"OFFLINE_EVAL_PASSED={report['passed']}")
    print(f"OFFLINE_EVAL_FAILED={report['failed']}")
