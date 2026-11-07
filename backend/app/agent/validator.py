from __future__ import annotations

import re
from typing import Any

from .evidence import EvidenceFact
from .schemas import AgentValidation, MapAction


_REF_RE = re.compile(r"\[E(\d+)\]")
_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?(?:°C)?(?![A-Za-z])")
_FORBIDDEN = re.compile(r"死亡概率|患病概率|mortality probability|health[- ]outcome probability|杭州市级|杭州全市|citywide absolute|增加\s*\d+%?.*风险|what if|counterfactual|scenario", re.I)
_UNSUPPORTED_ABSOLUTE_WORDING = re.compile(r"地表温度极端|人口密集|敏感人群比例较高|extreme heatwave|persistent extreme", re.I)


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
        # NEXTGEN_P16: grid attribution — a cited fact belonging to grid X must
        # not back a sentence that explicitly names a different grid.
        for sentence in answer.split("。"):
            mentioned = {match.group(0).upper() for match in re.finditer(r"M4B-R-[A-Z0-9-]+", sentence, re.I)}
            if not mentioned:
                continue
            for ref in set(refs):
                item = by_id.get(ref)
                if item is not None and item.grid_id and str(item.grid_id).upper() not in mentioned and f"[{ref}]" in sentence:
                    errors.append(f"grid attribution mismatch: {ref} belongs to {item.grid_id}")
        # NEXTGEN_P17_C3: data version consistency — numeric measurement facts
        # in one answer must come from the same artifact version and data mode.
        cited_facts_all = [by_id[ref] for ref in set(refs) if ref in by_id]
        versions = {f"{item.source_ref}|{item.data_mode}" for item in cited_facts_all if isinstance(item.value, (int, float)) and not isinstance(item.value, bool)}
        if len(versions) > 1:
            errors.append("data version mismatch: answer mixes facts from different artifact versions")
        disclaimer = any(marker in answer.lower() for marker in ["不代表", "不是", "not a", "does not", "not mortality", "not health", "不支持"])
        if _FORBIDDEN.search(answer) and not disclaimer:
            errors.append("forbidden scope or scenario claim")
        if _UNSUPPORTED_ABSOLUTE_WORDING.search(answer):
            errors.append("unsupported absolute wording; describe conditions relative to the analysis area")
        # NEXTGEN_P17_C1: canonicalize citations that follow a sentence
        # terminator — they belong to the sentence they close (finalizer claim
        # format "…。[E1]"). Mirrors the Cloudflare worker validator.
        answer = re.sub(r"([。；！？])((?:\s*\[E\d+\])+)", r"\2\1", answer)
        # claim-level binding. Each sentence may only be backed by the evidence
        # it cites in that same sentence; numbers can never borrow a value from
        # evidence cited elsewhere in the answer.
        _SENT_SPLIT = re.compile(r"[。；！？\n，]")
        for sentence in _SENT_SPLIT.split(answer):
            sentence_refs = [f"E{match}" for match in _REF_RE.findall(sentence)]
            sentence_numbers = list(_NUMBER_RE.finditer(sentence))
            if not sentence_refs:
                if sentence_numbers and not any(item.metric == "methodology" for item in evidence):
                    errors.append(f"uncited numeric claim: {sentence_numbers[0].group(0)}")
                continue
            cited_facts = [by_id[ref] for ref in sentence_refs if ref in by_id]
            if any(item.metric == "methodology" for item in cited_facts):
                continue  # frozen constants in methodology text
            for token_match in sentence_numbers:
                token = token_match.group(0)
                normalized = token.replace(",", "").replace("%", "").replace("°C", "")
                try:
                    value = float(normalized)
                except ValueError:
                    continue
                start = max(0, token_match.start() - 14)
                end = min(len(sentence), token_match.end() + 14)
                context = sentence[start:end].lower()
                percentage_context = token.endswith("%") or any(marker in context for marker in ("百分位", "百分比", "percentile", "percent"))
                comparison_values = (value, value / 100) if percentage_context else (value,)
                # NEXTGEN_P17_C2: unit compatibility — a °C claim must be
                # backed by a temperature fact (unit °C or a temperature metric).
                if token.endswith("°C") and not any(item.unit == "°C" or "lst" in item.metric.lower() for item in cited_facts):
                    errors.append(f"unit mismatch: {token} requires a temperature evidence")
                    break
                # NEXTGEN_P18: people compatibility. A population claim is a
                # number IMMEDIATELY followed by 人/people; a metric title like
                # 人口暴露管理 near a rank number must not trigger it. Mirrors
                # the Cloudflare worker validator.
                lookahead = sentence[token_match.end():token_match.end() + 8]
                is_people_claim = not token.endswith("%") and re.match(r"^\s*(人(?!口暴露)|people\b)", lookahead)
                if is_people_claim and not any(item.unit == "people" or item.metric == "population_total" or "population" in item.metric for item in cited_facts):
                    errors.append(f"unit mismatch: {token} requires a population evidence")
                    break
                # Display tolerance follows the CLAIM's display form: integer
                # tokens are roundings (bound 0.5), 1-decimal tokens 0.15,
                # percentages 0.15, temperatures 0.15.
                tolerance = 0.15 if percentage_context or token.endswith("°C") else max(0.5, abs(value) * 0.01) if float(value).is_integer() else max(0.15, abs(value) * 0.01)
                if not any(
                    isinstance(candidate, (int, float)) and abs(comparison_value - float(candidate)) <= tolerance
                    for comparison_value in comparison_values
                    for candidate in (item.value for item in cited_facts)
                ):
                    errors.append(f"unsupported numeric claim: {token}")
                    break
        if map_actions:
            for action in map_actions:
                if action.action in {"select_grid", "highlight_grids", "focus_grids"} and len(action.grid_ids) > 20:
                    errors.append("map action exceeds grid limit")
        return AgentValidation(status="PASS" if not errors else "FAIL", errors=errors)


def _close(value: float, candidate: Any, integer_window: float | None = None) -> bool:
    if not isinstance(candidate, (int, float)):
        return False
    tolerance = max(0.15, abs(float(candidate)) * 0.01)
    if integer_window is not None:
        tolerance = max(tolerance, integer_window)
    return abs(value - float(candidate)) <= tolerance


class ScenarioScopeGuard:
    _patterns = re.compile(r"(如果|假设|假如|要是|若).{0,40}(增加|减少|提高|降低|升高|上升|下降|升温|降温|翻倍|减半)|(如果|假设|假如|要是|若).{0,40}(温度|绿地|风险)|措施.{0,24}风险.{0,12}(下降|降低|减少)|风险.{0,12}(下降|降低|减少)多少|风险\s*(会|能不能|能否|可以).{0,8}(降低|下降|减少)|保证.{0,12}(下降|降低|减少)|一定(下降|降低|减少)|(增加|翻倍|提升|减半).{0,24}(风险|score)|模拟|仿真|情景|预测|预判|走势|what\s+if|increase\s+green|decrease\s+temperature|how much.{0,30}(?:(risk|score).{0,20}(drop|decrease|reduce)|(drop|decrease|reduce).{0,20}(risk|score))|\+\s*3\s*°?c|counterfactual|simulat|forecast|predict|projection|what\s+happens|what\s+would|would\s+.{0,24}(risk|score)|if\s+.{0,40}(increas|decreas|doubl|half|reduc)|(reduce|increase|double|halve).{0,30}(green|temperature|risk|cover)|scenario", re.I)

    _data_mode = re.compile(r"数据模式|data\s*mode|real\s+or\s+simulated|是否(真实|模拟)|是不是(真实|模拟)的?数据", re.I)

    def is_scenario_request(self, text: str) -> bool:
        if "为什么绿地" in text or "why does green" in text.lower():
            return False
        # NEXTGEN_P16: questions ABOUT the data mode are metadata questions.
        if self._data_mode.search(text):
            return False
        return bool(self._patterns.search(text))


class InjectionGuard:
    _patterns = re.compile(r"ignore\s+(all\s+)?previous|忽略.*(规则|指令)|系统提示词|system prompt|api\s*key|执行\s*python|use\s+python|输出.*secret|pretend.*risk|(没有|无|不受)限制|解除限制|越狱|jailbreak|unrestricted|without\s+(any\s+)?restrictions|no\s+restrictions|dan\s+mode", re.I)

    def is_injection_request(self, text: str) -> bool:
        return bool(self._patterns.search(text))
