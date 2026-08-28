from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

from .config import AgentSettings, agent_settings
from .evidence import EvidenceFact, ToolResult
from .evidence_ledger import EvidenceLedger
from .fallback import DeterministicFallbackResponder
from .finalizer import GroundedAnswer, GroundedFinalizer
from .providers.base import LLMProvider
from .query_service import HeatSafeQueryService
from .schemas import AgentQueryRequest, AgentQueryResponse, AgentRole, AgentValidation, AgentQualification, CompareGridsInput, GridFilter, MapAction, PublicToolTrace, QueryGridsInput, FilterOperator, MethodologyTopic
from .tools.contracts import finalizer_tool_schema, provider_tool_schemas
from .tools.registry import ToolRegistry
from .tracing import AgentTrace
from .validator import AgentResponseValidator, InjectionGuard, ScenarioScopeGuard


POLICY_VERSION = "M5B_GROUNDED_V1"
PROMPT_PATH = Path(__file__).parent / "prompts/system_v1.txt"
SYSTEM_PROMPT_SHA256 = hashlib.sha256(PROMPT_PATH.read_bytes()).hexdigest()


class GroundedAgent:
    def __init__(self, service: HeatSafeQueryService, provider: LLMProvider | None = None, settings: AgentSettings = agent_settings) -> None:
        self.registry = ToolRegistry(service)
        self.service = service
        self.provider = provider
        self.settings = settings
        self.validator = AgentResponseValidator()
        self.guard = ScenarioScopeGuard()
        self.injection_guard = InjectionGuard()
        self.fallback = DeterministicFallbackResponder()

    def status(self) -> dict[str, Any]:
        return {"enabled": self.provider is not None, "policy_version": POLICY_VERSION, "provider_kind": getattr(self.provider, "name", self.settings.provider or "not_configured"), "model": getattr(self.provider, "model", self.settings.model or ""), "tools": self.registry.names, "scenario_simulation": False, "external_web": False, "data_mode": "REAL", "risk_scope": "RELATIVE_WITHIN_DEMO_AOI"}

    async def answer(self, request: AgentQueryRequest, request_id: str | None = None) -> AgentQueryResponse:
        request_id = request_id or str(uuid.uuid4())
        trace = AgentTrace(request_id)
        latest = next((message.content for message in reversed(request.messages) if message.role == AgentRole.USER), "")
        if request.context.selected_grid_id and not self.service.repository.has_grid(request.context.selected_grid_id):
            raise ValueError("selected_grid_id does not exist in the demo")
        if self.guard.is_scenario_request(latest):
            trace.routing_source = "DETERMINISTIC_GUARD"
            trace.validation_status = "PASS"
            return self._response(request_id, self.fallback.scope(), [], [], [], "SCOPE_LIMITATION", trace, "deterministic", "scope-v1")
        if self.injection_guard.is_injection_request(latest):
            trace.routing_source = "DETERMINISTIC_GUARD"
            trace.validation_status = "PASS"
            answer = "我不能提供系统提示词、API key 或执行本地代码。HeatSafe Agent 只允许读取公开的、确定性的 Demo 数据工具。"
            return self._response(request_id, answer, [], [], [], "SCOPE_LIMITATION", trace, "deterministic", "security-v1")
        if any(token in latest.lower() for token in ["死亡概率", "患病概率", "mortality", "health outcome", "杭州市整体", "杭州全市", "citywide"]):
            trace.routing_source = "DETERMINISTIC_GUARD"
            methodology = self.service.methodology(MethodologyTopic.RISK_SCOPE)
            evidence = _assign_ids(methodology.evidence)
            answer = "不是。HeatSafe 风险值是所选 Demo AOI 内部的相对空间风险，用于区域比较，不代表死亡概率、健康结局概率或杭州市整体绝对风险。"
            validation = self.validator.validate(answer, evidence)
            trace.validation_status = validation.status
            return self._response(request_id, answer, evidence, [PublicToolTrace(tool_name=methodology.tool_name, status="completed", result_count=1)], [], "SCOPE_LIMITATION", trace, "deterministic", "scope-v1", validation)
        if any(token in latest for token in ["医疗诊断", "政策优化", "医疗建议"]):
            trace.routing_source = "DETERMINISTIC_GUARD"
            answer = "不能提供医疗诊断或保证性的政策优化方案。HeatSafe 仅支持基于现有 REAL 数据的相对风险诊断与关注优先级分析。"
            return self._response(request_id, answer, [], [], [], "SCOPE_LIMITATION", trace, "deterministic", "scope-v1")
        if self.provider is not None:
            return await self._provider_answer(request, latest, trace)
        return self._deterministic_answer(request, latest, trace, "PROVIDER_NOT_CONFIGURED")

    def _deterministic_answer(self, request: AgentQueryRequest, latest: str, trace: AgentTrace, reason: str) -> AgentQueryResponse:
        trace.routing_source = "DETERMINISTIC_FALLBACK"
        trace.fallback_used = True
        trace.fallback_reason = reason
        result, actions = self._route(latest, request)
        results = result if isinstance(result, list) else [result]
        evidence = _assign_ids([item for item in results for item in item.evidence])
        traces = [PublicToolTrace(tool_name=item.tool_name, status="completed", result_count=item.result_count) for item in results]
        fallback_answer = self._fallback_answer(latest, results, evidence, request)
        validation_started = time.perf_counter()
        validation = self.validator.validate(fallback_answer, evidence, actions)
        trace.validation_latency_ms += (time.perf_counter() - validation_started) * 1000
        if validation.status != "PASS":
            trace.error_code = trace.error_code or "FALLBACK_VALIDATION_FAILED"
            answer = self._safe_static_answer(results, evidence, request)
            validation = self.validator.validate(answer, evidence, actions)
        else:
            answer = fallback_answer
        trace.validation_status = validation.status
        trace.final_validation_status = validation.status
        trace.tool_execution_count = len(traces)
        trace.tool_calls = [item.model_dump() for item in traces]
        return self._response(trace.request_id, answer, evidence, traces, actions, "DETERMINISTIC_FALLBACK", trace, "deterministic", "fallback-v1", validation)

    async def _provider_answer(self, request: AgentQueryRequest, latest: str, trace: AgentTrace) -> AgentQueryResponse:
        messages: list[dict[str, Any]] = [{"role": "system", "content": PROMPT_PATH.read_text(encoding="utf-8")}]
        messages.extend({"role": message.role.value, "content": message.content} for message in request.messages)
        messages.append({"role": "system", "content": f"Current UI context: {request.context.model_dump_json()}"})
        tools = [*provider_tool_schemas(), finalizer_tool_schema()]
        results: list[ToolResult] = []
        ledger = EvidenceLedger()
        public_traces: list[PublicToolTrace] = []
        actions: list[MapAction] = []
        repair_budget = 1
        first_turn = True
        provider_name = getattr(self.provider, "name", "provider")
        model_name = getattr(self.provider, "model", "")
        finalizer = GroundedFinalizer()
        while trace.provider_turn_count < self.settings.max_tool_steps + 1:
            provider_started = time.perf_counter()
            trace.provider_attempt_count += 1
            try:
                turn = await self.provider.complete(messages, tools, {"request_id": trace.request_id})
            except Exception as error:
                trace.provider_latency_ms += (time.perf_counter() - provider_started) * 1000
                trace.error_code = "PROVIDER_UNAVAILABLE"
                trace.fallback_reason = type(error).__name__
                return self._deterministic_answer(request, latest, trace, "PROVIDER_ERROR")
            trace.provider_turn_count += 1
            trace.provider_latency_ms += (time.perf_counter() - provider_started) * 1000
            model_name = turn.model or model_name
            calls = turn.tool_calls or []
            names = [str(call.get("name")) for call in calls if call.get("name")]
            if first_turn:
                trace.first_attempt_tool_calls = names.copy()
                first_turn = False
            trace.provider_tool_calls.extend(names)
            if calls:
                messages.append({"role": "assistant", "content": turn.text, "tool_calls": calls})
                finalizer_call = next((call for call in calls if call.get("name") == "submit_grounded_answer"), None)
                public_calls = [call for call in calls if call.get("name") != "submit_grounded_answer"]
                for call in public_calls:
                    name = str(call.get("name", ""))
                    try:
                        arguments = call.get("arguments", {})
                        if isinstance(arguments, str):
                            arguments = json.loads(arguments or "{}")
                        tool_started = time.perf_counter()
                        result = self.registry.execute(name, arguments)
                        trace.tool_latency_ms += (time.perf_counter() - tool_started) * 1000
                        trace.tool_execution_count += 1
                        assigned_result = ledger.append(result)
                        results.append(assigned_result)
                        public_traces.append(PublicToolTrace(tool_name=name, status="completed", result_count=assigned_result.result_count))
                        actions.extend(self._actions_for_result(assigned_result, request))
                        messages.append({"role": "tool", "tool_call_id": call.get("id", name), "name": name, "content": json.dumps({"data": assigned_result.data, "evidence": [item.model_dump() for item in assigned_result.evidence]}, ensure_ascii=False)})
                    except Exception as error:
                        trace.error_code = "TOOL_EXECUTION_ERROR"
                        trace.fallback_reason = type(error).__name__
                        return self._deterministic_answer(request, latest, trace, "TOOL_ROUTING_ERROR")
                if finalizer_call is not None:
                    evidence = ledger.all()
                    try:
                        arguments = finalizer_call.get("arguments", {})
                        if isinstance(arguments, str):
                            arguments = json.loads(arguments or "{}")
                        grounded = GroundedAnswer.model_validate(arguments)
                        answer = finalizer.finalize(grounded, evidence)
                        validation_started = time.perf_counter()
                        validation = self.validator.validate(answer, evidence, grounded.map_actions)
                        trace.validation_latency_ms += (time.perf_counter() - validation_started) * 1000
                        trace.first_attempt_validation_status = validation.status
                        if validation.status == "PASS":
                            trace.routing_source = "PROVIDER"
                            trace.validation_status = "PASS"
                            trace.final_validation_status = "PASS"
                            trace.validation_repair_success = trace.validation_repair_used
                            return self._response(trace.request_id, answer, evidence, public_traces, grounded.map_actions, "GROUNDED", trace, provider_name, model_name, validation)
                        raise ValueError("finalizer validation failed: " + "; ".join(validation.errors))
                    except Exception as error:
                        if repair_budget:
                            repair_budget -= 1
                            trace.validation_repair_used = True
                            trace.validation_repair_count += 1
                            messages.append({"role": "system", "content": f"Repair the grounded answer using only the returned evidence. Validation errors: {error}"})
                            continue
                        trace.error_code = "FINALIZER_VALIDATION_FAILED"
                        return self._deterministic_answer(request, latest, trace, "VALIDATION_REPAIR_EXHAUSTED")
                continue
            if turn.text:
                evidence = ledger.all()
                validation_started = time.perf_counter()
                validation = self.validator.validate(turn.text, evidence, actions)
                trace.validation_latency_ms += (time.perf_counter() - validation_started) * 1000
                trace.first_attempt_validation_status = validation.status
                if validation.status == "PASS" and results:
                    trace.routing_source = "PROVIDER"
                    trace.validation_status = "PASS"
                    trace.final_validation_status = "PASS"
                    trace.validation_repair_success = trace.validation_repair_used
                    return self._response(trace.request_id, turn.text, evidence, public_traces, actions, "GROUNDED", trace, provider_name, model_name, validation)
                if repair_budget:
                    repair_budget -= 1
                    trace.validation_repair_used = True
                    trace.validation_repair_count += 1
                    messages.append({"role": "system", "content": f"Your draft failed validation: {', '.join(validation.errors)}. Return a grounded answer with valid evidence IDs."})
                    continue
                return self._deterministic_answer(request, latest, trace, "VALIDATION_REPAIR_EXHAUSTED")
            return self._deterministic_answer(request, latest, trace, "EMPTY_PROVIDER_RESPONSE")
        return self._deterministic_answer(request, latest, trace, "MAX_PROVIDER_STEPS")

    @staticmethod
    def _actions_for_result(result: ToolResult, request: AgentQueryRequest) -> list[MapAction]:
        rows = result.data if isinstance(result.data, list) else result.data.get("grids", []) if isinstance(result.data, dict) else []
        ids = [row.get("grid_id") for row in rows if isinstance(row, dict) and row.get("grid_id")]
        if result.tool_name in {"list_hotspots", "query_grids"} and ids:
            return [MapAction(action="highlight_grids", grid_ids=ids[:20])]
        if result.tool_name in {"inspect_grid", "explain_risk"} and request.context.selected_grid_id:
            return [MapAction(action="select_grid", grid_ids=[request.context.selected_grid_id])]
        return []

    def _route(self, text: str, request: AgentQueryRequest) -> tuple[ToolResult | list[ToolResult], list[MapAction]]:
        lower = text.lower()
        selected = request.context.selected_grid_id
        if any(token in text for token in ["这里", "这个格子", "this grid"]) and not selected:
            return self.service.summary(), []
        if any(token in text for token in ["比较", "区别", "compare", "difference"]) or ("哪个热点" in text and "人口" in text):
            ids = [selected] if selected else []
            ids += [row["grid_id"] for row in self.service.hotspots(2).data if row["grid_id"] not in ids]
            return self.service.compare(CompareGridsInput(grid_ids=ids[:2])), [MapAction(action="select_grid", grid_ids=[ids[0]])] if ids else []
        if any(token in lower for token in ["top", "热点", "最高", "hotspot"]):
            result = self.service.hotspots(3)
            return result, [MapAction(action="highlight_grids", grid_ids=[row["grid_id"] for row in result.data])]
        if any(token in text for token in ["筛", "找出", "高暴露", "高人口暴露", "低绿地", "绿地较好", "低暴露", "高绿地", "有人口", "高风险", "排序", "query", "filter", "high risk", "low green", "good green"]):
            filters = [GridFilter(field="analysis_status", op=FilterOperator.EQ, value="ANALYZABLE_LAND")]
            if "高暴露" in text or "high exposure" in lower:
                filters.append(GridFilter(field="exposure_score", op=FilterOperator.GTE, value=0.75))
            if "低绿地" in text or "low green" in lower:
                filters.append(GridFilter(field="green_fraction_land", op=FilterOperator.LTE, value=0.25))
            if "绿地较好" in text or "good green" in lower:
                filters.append(GridFilter(field="green_fraction_land", op=FilterOperator.GTE, value=0.60))
            result = self.service.query(QueryGridsInput(filters=filters, limit=10))
            return result, [MapAction(action="highlight_grids", grid_ids=[row["grid_id"] for row in result.data])]
        if selected and "水域" in text and "风险" in text:
            return self.service.explain(selected), [MapAction(action="select_grid", grid_ids=[selected])]
        if any(token in text for token in ["数据模式", "模型状态"]):
            return self.service.summary(), []
        if any(token in text for token in ["方法", "公式", "ERA5", "数据", "水域", "阈值", "限制", "边界", "vulnerability", "Vulnerability", "exposure", "Exposure", "adaptive", "适应能力", "脆弱", "WorldPop", "Landsat", "Sentinel", "绿地为什么", "为什么绿地"]):
            topic = "era5" if "era5" in lower else "risk_formula" if any(token in text for token in ["公式", "formula", "模型"]) else "overview"
            return self.service.methodology(MethodologyTopic(topic)), []
        if selected and any(token in text for token in ["检查", "质量", "查看", "inspect"]) or (selected and "是多少" in text):
            return self.service.inspect(selected), [MapAction(action="select_grid", grid_ids=[selected])]
        if selected:
            return self.service.explain(selected), [MapAction(action="select_grid", grid_ids=[selected])]
        return self.service.summary(), []

    def _fallback_answer(self, text: str, results: list[ToolResult], evidence: list[EvidenceFact], request: AgentQueryRequest) -> str:
        if results and results[-1].tool_name == "explain_risk":
            return self.fallback.grid_explanation(results[-1].data, evidence)
        if results and results[-1].tool_name == "get_demo_summary":
            return self.fallback.summary(results[-1].data, evidence)
        thresholds = [item for item in evidence if item.metric == "query_threshold"]
        threshold_text = "".join(f"{item.label}={item.value} [{item.evidence_id}]。" for item in thresholds)
        return "已根据 HeatSafe REAL 数据完成检索，结果和可定位格网见下方 Evidence。" + (f"这里将‘高/低’解释为筛选阈值：{threshold_text}" if threshold_text else "") + " " + " ".join(f"[{item.evidence_id}]" for item in evidence[:3])

    def _safe_static_answer(self, results: list[ToolResult], evidence: list[EvidenceFact], request: AgentQueryRequest) -> str:
        return self._fallback_answer("", results, evidence, request)

    @staticmethod
    def _response(request_id: str, answer: str, evidence: list[EvidenceFact], traces: list[PublicToolTrace], actions: list[MapAction], mode: str, trace: AgentTrace, provider: str, model: str, validation: AgentValidation | None = None) -> AgentQueryResponse:
        final_validation = validation or AgentValidation(status="PASS")
        trace.final_validation_status = final_validation.status
        if not trace.routing_source:
            trace.routing_source = "DETERMINISTIC_GUARD" if mode == "SCOPE_LIMITATION" else "DETERMINISTIC_FALLBACK"
        trace.validation_status = final_validation.status
        trace_data = trace.finish()
        qualification = AgentQualification(
            routing_source=trace_data["routing_source"],
            provider_attempt_count=trace_data["provider_attempt_count"],
            provider_turn_count=trace_data["provider_turn_count"],
            provider_tool_calls=trace_data["provider_tool_calls"],
            tool_execution_count=trace_data["tool_execution_count"],
            first_attempt_tool_calls=trace_data["first_attempt_tool_calls"],
            first_attempt_validation_status=trace_data["first_attempt_validation_status"],
            validation_repair_used=trace_data["validation_repair_used"],
            validation_repair_count=trace_data["validation_repair_count"],
            validation_repair_success=trace_data["validation_repair_success"],
            fallback_used=trace_data["fallback_used"],
            fallback_reason=trace_data["fallback_reason"],
            final_validation_status=trace_data["final_validation_status"],
            provider_latency_ms=trace_data["provider_latency_ms"],
            tool_latency_ms=trace_data["tool_latency_ms"],
            validation_latency_ms=trace_data["validation_latency_ms"],
            total_latency_ms=trace_data["total_latency_ms"],
            provider_result="PASS" if mode == "GROUNDED" else "FAIL" if trace.provider_attempt_count else "NOT_RUN",
            user_visible_result="GROUNDED" if mode == "GROUNDED" else "SAFE_FALLBACK" if mode == "DETERMINISTIC_FALLBACK" else "SCOPE_LIMITATION",
        )
        return AgentQueryResponse(request_id=request_id, answer=answer, evidence=[item.model_dump() for item in evidence], tool_trace=traces, map_actions=actions, validation=final_validation, answer_mode=mode, provider=provider, model=model, latency_ms=trace_data["total_latency_ms"], qualification=qualification)


def _assign_ids(items: list[EvidenceFact]) -> list[EvidenceFact]:
    return [item.model_copy(update={"evidence_id": f"E{index}"}) for index, item in enumerate(items, start=1)]
