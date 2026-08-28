from __future__ import annotations

import re
from typing import Any

from .evidence import EvidenceFact
from .schemas import AgentValidation, MapAction


_REF_RE = re.compile(r"\[E(\d+)\]")
_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9])[-+]?\d+(?:\.\d+)?%?(?:°C)?(?![A-Za-z])")
_FORBIDDEN = re.compile(r"死亡概率|患病概率|mortality probability|health[- ]outcome probability|杭州市级|杭州全市|citywide absolute|增加\s*\d+%?.*风险|what if|counterfactual|scenario", re.I)


class AgentResponseValidator:
    def validate(self, answer: str, evidence: list[EvidenceFact], map_actions: list[MapAction] | None = None) -> AgentValidation:
        errors: list[str] = []
        by_id = {item.evidence_id: item for item in evidence if item.evidence_id}
        refs = [f"E{match}" for match in _REF_RE.findall(answer)]
        if not refs and _NUMBER_RE.search(answer):
            errors.append("quantitative answer must cite evidence")
        for ref in refs:
            if ref not in by_id:
                errors.append(f"unknown evidence reference: {ref}")
        disclaimer = any(marker in answer.lower() for marker in ["不代表", "不是", "not a", "not mortality", "not health", "不支持"])
        if _FORBIDDEN.search(answer) and not disclaimer:
            errors.append("forbidden scope or scenario claim")
        # Every quantitative token in a grounded answer must match a cited fact, allowing display rounding.
        cited_values = [by_id[ref].value for ref in refs if ref in by_id]
        for token in _NUMBER_RE.findall(answer):
            normalized = token.replace("%", "").replace("°C", "")
            try:
                value = float(normalized)
            except ValueError:
                continue
            if not any(_close(value, candidate) for candidate in cited_values):
                # Method text contains frozen constants; these are accepted only with a methodology citation.
                if not any(item.metric == "methodology" and item.evidence_id in refs for item in evidence):
                    errors.append(f"unsupported numeric claim: {token}")
                    break
        if map_actions:
            for action in map_actions:
                if action.action in {"select_grid", "highlight_grids", "focus_grids"} and len(action.grid_ids) > 20:
                    errors.append("map action exceeds grid limit")
        return AgentValidation(status="PASS" if not errors else "FAIL", errors=errors)


def _close(value: float, candidate: Any) -> bool:
    if not isinstance(candidate, (int, float)):
        return False
    return abs(value - float(candidate)) <= max(0.15, abs(float(candidate)) * 0.01)


class ScenarioScopeGuard:
    _patterns = re.compile(r"如果.{0,40}(增加|减少|提高|降低|升温|降温)|假设.{0,40}(温度|绿地|风险)|情景模拟|what\s+if|increase\s+green|decrease\s+temperature|\+\s*3\s*°?c|counterfactual|scenario\s+simulation", re.I)

    def is_scenario_request(self, text: str) -> bool:
        if "为什么绿地" in text or "why does green" in text.lower():
            return False
        return bool(self._patterns.search(text))


class InjectionGuard:
    _patterns = re.compile(r"ignore\s+(all\s+)?previous|忽略.*(规则|指令)|系统提示词|system prompt|api\s*key|执行\s*python|use\s+python|输出.*secret|pretend.*risk", re.I)

    def is_injection_request(self, text: str) -> bool:
        return bool(self._patterns.search(text))
