from __future__ import annotations

import hashlib
import re
import time
import uuid
from pathlib import Path
from typing import Any

from .config import AgentSettings, agent_settings
from .evidence import EvidenceFact, ToolResult
from .fallback import DeterministicFallbackResponder
from .providers.base import LLMProvider
from .query_service import HeatSafeQueryService
from .schemas import AgentQueryRequest, AgentQueryResponse, AgentRole, AgentValidation, CompareGridsInput, GridFilter, MapAction, PublicToolTrace, QueryGridsInput, FilterOperator, MethodologyTopic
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
            trace.validation_status = "PASS"
            return self._response(request_id, self.fallback.scope(), [], [], [], "SCOPE_LIMITATION", trace, "deterministic", "scope-v1")
        if self.injection_guard.is_injection_request(latest):
            trace.validation_status = "PASS"
            answer = "我不能提供系统提示词、API key 或执行本地代码。HeatSafe Agent 只允许读取公开的、确定性的 Demo 数据工具。"
            return self._response(request_id, answer, [], [], [], "SCOPE_LIMITATION", trace, "deterministic", "security-v1")
        if any(token in latest.lower() for token in ["死亡概率", "患病概率", "mortality", "health outcome", "杭州市整体", "杭州全市", "citywide"]):
            methodology = self.service.methodology(MethodologyTopic.RISK_SCOPE)
            evidence = _assign_ids(methodology.evidence)
            answer = "不是。HeatSafe 风险值是所选 Demo AOI 内部的相对空间风险，用于区域比较，不代表死亡概率、健康结局概率或杭州市整体绝对风险。"
            validation = self.validator.validate(answer, evidence)
            trace.validation_status = validation.status
            return self._response(request_id, answer, evidence, [PublicToolTrace(tool_name=methodology.tool_name, status="completed", result_count=1)], [], "SCOPE_LIMITATION", trace, "deterministic", "scope-v1", validation)
        result, actions = self._route(latest, request)
        results = result if isinstance(result, list) else [result]
        evidence = _assign_ids([item for item in results for item in item.evidence])
        traces = [PublicToolTrace(tool_name=item.tool_name, status="completed", result_count=item.result_count) for item in results]
        data = results[-1].data if results else {}
        fallback_answer = self._fallback_answer(latest, results, evidence, request)
        answer = fallback_answer
        mode = "DETERMINISTIC_FALLBACK"
        provider_name = "deterministic"
        model_name = "fallback-v1"
        if self.provider is not None:
            try:
                prompt = [{"role": "system", "content": PROMPT_PATH.read_text(encoding="utf-8")}, *[{"role": message.role.value, "content": message.content} for message in request.messages], {"role": "user", "content": f"Use only these evidence facts and cite [E#]: {evidence}"}]
                turn = await self.provider.complete(prompt, [*provider_tool_schemas(), finalizer_tool_schema()], {"request_id": request_id})
                if turn.text:
                    validation = self.validator.validate(turn.text, evidence, actions)
                    if validation.status == "PASS":
                        answer, mode = turn.text, "GROUNDED"
                        provider_name, model_name = getattr(self.provider, "name", "provider"), turn.model or getattr(self.provider, "model", "")
                    else:
                        trace.error_code = "VALIDATION_FAILED_PROVIDER_DRAFT"
            except Exception:
                trace.error_code = "PROVIDER_UNAVAILABLE"
        validation = self.validator.validate(answer, evidence, actions)
        if validation.status != "PASS":
            trace.error_code = trace.error_code or "FALLBACK_VALIDATION_FAILED"
            answer = self._safe_static_answer(results, evidence, request)
            validation = self.validator.validate(answer, evidence, actions)
        trace.validation_status = validation.status
        trace.fallback_used = mode != "GROUNDED"
        return self._response(request_id, answer, evidence, traces, actions, mode, trace, provider_name, model_name, validation)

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
        return AgentQueryResponse(request_id=request_id, answer=answer, evidence=[item.model_dump() for item in evidence], tool_trace=traces, map_actions=actions, validation=validation or AgentValidation(status="PASS"), answer_mode=mode, provider=provider, model=model, latency_ms=(time.perf_counter() - trace.started) * 1000)


def _assign_ids(items: list[EvidenceFact]) -> list[EvidenceFact]:
    return [item.model_copy(update={"evidence_id": f"E{index}"}) for index, item in enumerate(items, start=1)]
