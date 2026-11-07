from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .schemas import AgentQueryRequest, FilterOperator, GridFilter, QueryGridsInput


QUERY_SEMANTIC_POLICY = "AGENT_QUERY_RELATIVE_SEMANTICS_V2"
HIGH_NORMALIZED_THRESHOLD = 0.75
LOW_NORMALIZED_THRESHOLD = 0.25


@dataclass(frozen=True)
class QueryIntent:
    filters: tuple[GridFilter, ...]
    labels: tuple[str, ...]
    sort_by: str | None = None
    sort_order: str | None = None
    semantic_intent: str = "UNCONSTRAINED"

    @property
    def constrained(self) -> bool:
        return bool(self.labels or self.sort_by)


def query_intent(text: str, service: Any) -> QueryIntent:
    lower = text.lower()
    filters: list[GridFilter] = []
    labels: list[str] = []

    high_terms = any(token in text for token in ("高", "较高", "比较高")) or any(
        token in lower for token in ("high", "higher")
    )
    high_exposure = (
        "高暴露" in text
        or "高人口暴露" in text
        or ("人口暴露" in text and high_terms)
        or "high exposure" in lower
        or "higher exposure" in lower
    )
    low_exposure = "低暴露" in text or "low exposure" in lower
    green_context = "绿地" in text or "绿化" in text
    good_green = any(token in text for token in (
        "绿地条件较好", "绿地条件不错", "绿地较好", "绿化相对较好", "绿化较好", "高绿地",
    )) or (green_context and any(token in text for token in ("较好", "不错", "相对好", "条件好"))) or any(
        token in lower for token in ("good green", "better green", "relatively green")
    )
    low_green = any(token in text for token in ("低绿地", "绿地较低", "绿地较差", "绿地少", "绿地不多")) or any(token in lower for token in ("low green", "little green", "less green"))
    populated = any(token in text for token in ("有人口", "有人居住", "有居民", "人口大于 0", "人口大于0")) or any(
        token in lower for token in ("populated", "inhabited", "population > 0", "population greater than 0")
    )
    land_scope = any(token in text for token in ("陆地", "可分析区域", "可分析网格", "可分析格网", "非水域")) or any(
        token in lower for token in ("analyzable land", "analysable land", "non-water", "land grid")
    )
    populated_land = populated and land_scope
    lst_metric = (
        "lst" in lower
        or "surface temperature" in lower
        or "地表温度" in text
        or "热一些" in text
        or "高温区域" in text
    )
    high_lst = lst_metric and (high_terms or any(token in text for token in ("热一些", "高温", "筛选")))
    high_risk = "高风险" in text or "high risk" in lower
    population_sort = any(token in text for token in (
        "按人口排序", "人口排序", "人口从多到少", "人口从高到低", "人口最多的排前面", "人口最多排前面",
    )) or any(
        token in lower for token in ("sort by population", "population order", "descending population", "population descending")
    )

    if not any((high_exposure, low_exposure, good_green, low_green, populated_land, high_lst, high_risk, population_sort)):
        return QueryIntent(filters=(), labels=())

    if land_scope or populated or not population_sort or any((high_exposure, low_exposure, good_green, low_green, high_lst, high_risk)):
        filters.append(GridFilter(field="analysis_status", op=FilterOperator.EQ, value="ANALYZABLE_LAND"))
        labels.append("ANALYZABLE_LAND")
    if high_exposure:
        filters.append(GridFilter(field="exposure_score", op=FilterOperator.GTE, value=HIGH_NORMALIZED_THRESHOLD))
        labels.append("EXPOSURE_HIGH")
    if low_exposure:
        filters.append(GridFilter(field="exposure_score", op=FilterOperator.LTE, value=LOW_NORMALIZED_THRESHOLD))
        labels.append("EXPOSURE_LOW")
    if good_green:
        filters.append(GridFilter(field="green_fraction_land", op=FilterOperator.GTE, value=service.relative_threshold("green_fraction_land", 0.75)))
        labels.append("GREEN_RELATIVELY_GOOD")
    if low_green:
        filters.append(GridFilter(field="green_fraction_land", op=FilterOperator.LTE, value=service.relative_threshold("green_fraction_land", 0.25)))
        labels.append("GREEN_RELATIVELY_LOW")
    if populated:
        filters.append(GridFilter(field="population_total", op=FilterOperator.GT, value=0))
        labels.append("POPULATION_POSITIVE")
    if high_lst:
        filters.append(GridFilter(field="lst_median_c", op=FilterOperator.GTE, value=service.relative_threshold("lst_median_c", 0.75)))
        labels.append("LST_RELATIVELY_HIGH")
    if high_risk:
        filters.append(GridFilter(field="risk_score", op=FilterOperator.GTE, value=service.relative_threshold("risk_score", 0.75)))
        labels.append("RISK_RELATIVELY_HIGH")
    semantic_intent = (
        "QUERY_HIGH_EXPOSURE_GOOD_GREEN" if high_exposure and good_green
        else "QUERY_POPULATED_LAND" if populated_land
        else "QUERY_HIGH_LST" if high_lst
        else "QUERY_POPULATION_DESC" if population_sort
        else "QUERY_CONSTRAINED"
    )
    return QueryIntent(
        filters=tuple(filters),
        labels=tuple(labels),
        sort_by="population_total" if population_sort else None,
        sort_order="desc" if population_sort else None,
        semantic_intent=semantic_intent,
    )


def query_completeness_errors(request: QueryGridsInput, intent: QueryIntent) -> list[str]:
    errors: list[str] = []
    for expected, label in zip(intent.filters, intent.labels, strict=True):
        if not any(_same_filter(actual, expected) for actual in request.filters):
            errors.append(f"missing required query constraint: {label} ({expected.field} {expected.op.value} {expected.value})")
    if intent.sort_by is not None and request.sort_by != intent.sort_by:
        errors.append(f"missing required query sort: {intent.sort_by} {intent.sort_order}")
    if intent.sort_order is not None and request.sort_order != intent.sort_order:
        errors.append(f"missing required query sort order: {intent.sort_by} {intent.sort_order}")
    return errors


def query_policy_instruction(intent: QueryIntent) -> str | None:
    if not intent.constrained:
        return None
    requirements: list[str] = []
    if intent.filters:
        filters = ", ".join(f"{item.field} {item.op.value} {item.value}" for item in intent.filters)
        requirements.append(f"its filters must include all of: {filters}")
    if intent.sort_by is not None:
        requirements.append(f"sort_by must be {intent.sort_by} and sort_order must be {intent.sort_order}")
    return (
        f"Deterministic query policy {QUERY_SEMANTIC_POLICY} applies to this request. "
        "If you call query_grids, " + "; and ".join(requirements) + ". "
        "Do not omit an explicit user constraint and do not substitute another threshold or sort."
    )


def normalize_compare_arguments(
    arguments: dict[str, Any],
    request: AgentQueryRequest,
    latest: str,
    service: Any,
) -> tuple[dict[str, Any], bool]:
    normalized = dict(arguments)
    raw_ids = normalized.get("grid_ids", [])
    if raw_ids is None:
        raw_ids = []
    if not isinstance(raw_ids, list):
        raise ValueError("compare_grids grid_ids must be a list")

    selected = request.context.selected_grid_id
    resolved: list[str] = []
    changed = False
    for raw in raw_ids:
        value = str(raw).strip()
        if service.repository.has_grid(value):
            resolved.append(value)
            continue
        reference = value.lower()
        if reference in {"selected", "current", "this", "selected_grid", "当前", "这里", "这个", "它"}:
            if not selected:
                raise ValueError("selected grid reference requires selected_grid_id")
            resolved.append(selected)
            changed = True
            continue
        rank = _rank_reference(reference)
        if rank is not None:
            resolved.append(service.resolve_hotspot_rank(rank))
            changed = True
            continue
        raise ValueError(f"unresolvable compare grid reference: {value}")

    if _mentions_second_rank(latest):
        if selected:
            rank_two = service.resolve_hotspot_rank(2)
            exact_pair = [selected, rank_two]
            changed = changed or resolved != exact_pair
            resolved = exact_pair
        elif len(resolved) < 2:
            raise ValueError("second-rank comparison requires selected_grid_id or two resolved grid IDs")

    deduplicated = list(dict.fromkeys(resolved))
    changed = changed or deduplicated != raw_ids
    if len(deduplicated) < 2:
        raise ValueError("compare_grids requires two resolvable grid IDs")
    if any(not service.repository.has_grid(grid_id) for grid_id in deduplicated):
        raise ValueError("compare_grids contains an unknown grid ID")
    normalized["grid_ids"] = deduplicated
    return normalized, changed


def _same_filter(actual: GridFilter, expected: GridFilter) -> bool:
    if actual.field != expected.field or actual.op != expected.op:
        return False
    if isinstance(actual.value, (int, float)) and isinstance(expected.value, (int, float)):
        return abs(float(actual.value) - float(expected.value)) <= 1e-12
    return actual.value == expected.value


def _rank_reference(value: str) -> int | None:
    if value in {"first", "top1", "top 1", "highest", "第一", "第一名", "最高"}:
        return 1
    if value in {"second", "second-ranked hotspot", "second ranked hotspot", "rank 2", "top2", "top 2", "第二", "第二名", "次高"}:
        return 2
    return None


def _mentions_second_rank(text: str) -> bool:
    lower = text.lower()
    return any(token in text for token in ("第二名", "第二", "次高")) or any(token in lower for token in ("second", "top2", "top 2"))


# ---------------------------------------------------------------------------
# NEXTGEN_P01: intent clarification support. Mirrors the Cloudflare worker
# (src/agent.ts) so both implementations stay behaviorally identical.
# ---------------------------------------------------------------------------
import re as _re

_DOMAIN_SIGNAL = _re.compile(
    r"风险|risk|热|heat|温|temper|population|人口|绿地|绿化|green|暴露|exposure|脆弱|vulnerab|"
    r"水域|water|lst|ndvi|地表|surface|贡献|contribution|驱动|driver|hazard|脆弱性|分析|analy|"
    r"worldpop|landsat|sentinel|era5|方法|method|公式|formula|数据|data|指标|metric|详情|detail|"
    r"高低|比较|compare|对比|区别|不同|difference|筛选|filter|query|排序|sort|热点|hotspot|top|"
    r"格网|grid|区域|area|遮荫|shade|避暑|cooling|排名|ranking|percentile|百分位|阈值|threshold|"
    r"限制|limitation|边界|boundary|模型|model|行动|action|措施|measure|"
    r"多少|几个|数量|demo|how many|how much|count|adaptive|capacity|proxy|qa|版本|合同|"
    r"intervention|mitigat|prioriti|统计|总数|多少个|水面|合计|时间|观测|采集|时点",
    _re.I,
)
_GRID_REFERENCE = _re.compile(
    r"M4B-R-|\bR\d{1,2}-C\d{1,2}\b|\bR\d{1,2}C\d{1,2}\b|格网|网格|选中|所选|这里|此地|此处|这个格子|上一个|之前|刚才|this grid|selected grid|current grid|\bselected\b",
    _re.I,
)
_UNSUPPORTED_METRIC = _re.compile(
    r"紫外线|紫外|air quality|空气质量|噪音|噪声|noise|降水|降雨|风速|湿度|humidity|uv",
    _re.I,
)

GRID_REFERENCE = _GRID_REFERENCE

CLARIFY_ZH = (
    "您的问题超出了 HeatSafe Agent 当前的能力范围。当前仅支持基于冻结观测数据的相对热风险诊断，"
    "可以：解释格网相对风险与构成（H/E/V/A）、列出高风险热点、比较格网、按条件筛选格网、"
    "说明数据来源与方法、给出行动优先级建议；不支持天气、空气质量、实时监测或对未来的数值推演。"
    "请选择一个格网，或换一种问法（例如“这个格网的风险构成是什么”“找出绿地较差且有人口的格网”）。"
)
CLARIFY_EN = (
    "Your question is outside HeatSafe Agent's current capabilities. The agent only supports "
    "relative heat-risk diagnostics on frozen observational data: explaining grid risk and its "
    "H/E/V/A composition, listing hotspots, comparing grids, filtering grids by conditions, "
    "explaining data sources and methods, and suggesting action priorities. Weather, air quality, "
    "real-time monitoring, and forward-looking numerical simulation are not supported. Select a "
    "grid or rephrase (e.g. \"What is the risk composition of this grid?\")."
)
BLOCK_ZH = "HeatSafe Agent 暂时无法生成通过证据校验的回答，已停止输出未经验证的内容。请稍后重试或换一种问法。"
MISSING_REF_ZH = "当前没有选中格网，我无法确定您指的是哪个格网。请先在地图上选择格网，或提供格网编号（例如 R16-C13）；也可以直接询问热点排名、条件筛选或数据方法说明。"
BLOCK_EN = (
    "HeatSafe Agent could not produce an answer that passes evidence validation and has withheld "
    "the unverified content. Please retry or rephrase your question."
)
MISSING_REF_EN = (
    "No grid is currently selected, so I cannot tell which grid you mean. Select one on the map or "
    "give a grid ID (e.g. R16-C13); you can also ask for hotspot rankings, filtered queries, or "
    "methodology explanations."
)


def is_clarify_request(text: str) -> bool:
    """A question with an unsupported metric, no routing entry, and no domain
    signal must receive an explicit clarification instead of a silent default
    answer (grid explanation or area summary)."""
    if _UNSUPPORTED_METRIC.search(text):
        return True
    if _GRID_REFERENCE.search(text):
        return False
    return not _DOMAIN_SIGNAL.search(text)


def referenced_grid_ids(text: str, repository: Any) -> list[str]:
    """Full M4B grid IDs plus short R##-C## forms resolved against the frozen
    artifact. Order-preserving, deduplicated."""
    ids: list[str] = [match.group(0).upper() for match in _re.finditer(r"M4B-R-[A-Z0-9-]+", text, _re.I)]
    if ids:
        return ids
    suffixes: dict[str, str] = {}
    for grid in repository.iter_grids():
        match = _re.search(r"(R\d{1,2}-C\d{1,2})$", str(grid["grid_id"]))
        if match:
            suffixes[match.group(1)] = str(grid["grid_id"])
    for match in _re.finditer(r"\bR(\d{1,2})-C(\d{1,2})\b", text):
        grid_id = suffixes.get(f"R{match.group(1)}-C{match.group(2)}")
        if grid_id and grid_id not in ids:
            ids.append(grid_id)
    return ids


# NEXTGEN_P16: routing-entry detection used only by the missing-context
# clarification guard (mirrors hasRouteSignal in the worker).
_COMPARE_TOKENS = ("比较", "对比", "区别", "不同", "哪个更", "比一比", "差多少", "谁更", "谁高", "差距", "差异",
                   "compare", "difference", "versus", " vs ", "risk gap", "second", "第二名", "第二", "次高")
_HOTSPOT_TOKENS = ("top", "热点", "最高", "最热", "最危险", "hottest", "rank highest", "most dangerous",
                   "riskiest", "前三", "前五", "hotspot")
_QUERY_TOKENS = ("筛", "找", "列出", "排列", "排给", "排一下", "看看", "有哪些", "绿地少", "绿地不多", "绿地较差", "高暴露", "人口暴露", "低绿地", "绿地较好",
                 "低暴露", "高绿地", "有人口", "高风险", "排序", "query", "filter", "find", "list", "show", "sort",
                 "high risk", "low green", "good green", "low-green", "good-green", "high-exposure", "populated",
                 "relatively green", "temperature", "surface temperature")
_META_TOKENS = ("数据模式", "模型状态", "方法", "公式", "era5", "数据", "水域", "阈值", "限制", "边界", "局限",
                "vulnerability", "exposure", "adaptive", "适应能力", "脆弱", "worldpop", "landsat", "sentinel",
                "calculat", "formula", "data", "method", "water", "exclusion", "limitation", "检查", "质量",
                "查看", "inspect", "数值", "指标", "详情")
_DEGREE_ADVERB = _re.compile(r"比较[高低大小多少好差]|对比[于跟和]")


def is_compare_request(text: str) -> bool:
    lower = text.lower()
    if _DEGREE_ADVERB.search(text):
        return any(token in lower for token in ("compare", "difference", "versus", " vs ", "risk gap", "second", "第二名", "第二", "次高")) or ("哪个热点" in text and "人口" in text)
    return any(token in lower for token in _COMPARE_TOKENS) or ("哪个热点" in text and "人口" in text)


def has_route_signal(text: str) -> bool:
    from .semantic_contract import action_recommendation_scope
    lower = text.lower()
    return (
        action_recommendation_scope(text) is not None
        or is_compare_request(text)
        or any(token in lower for token in _HOTSPOT_TOKENS)
        or any(token in lower for token in _QUERY_TOKENS)
        or any(token in lower for token in _META_TOKENS)
    )


# NEXTGEN_P17_B/D: anaphora, pseudo grid IDs, cross-domain hazards.
ANAPHORA_RE = _re.compile(r"它(?!们)|那个|这个|刚才|上一个|(^|，|。|\s)那.{0,8}呢|the previous one|that grid|the selected area|previous grid", _re.I)
PSEUDO_ID_RE = _re.compile(r"\b[A-Z][A-Z0-9_]*_[A-Z0-9_]*\b|\b[A-Z]{2,}-\d+\b")
CROSS_DOMAIN_RE = _re.compile(r"火灾|消防|洪水|地震|治安|犯罪|fire risk|flood|earthquake|crime", _re.I)
RANK_ONE_RE = _re.compile(r"风险第一|排名第一|第一名|最高风险.*格网|^第一名|risk rank 1|the top( |-)ranked grid|the first( |-)ranked grid", _re.I)

CROSS_DOMAIN_ZH = (
    "火灾、洪水、地震与治安风险不在 HeatSafe 的分析范围内。HeatSafe 仅基于冻结观测制品"
    "提供相对高温风险诊断，不能替代其他灾种的风险模型。"
)
CROSS_DOMAIN_EN = (
    "Fire, flood, seismic and public-safety risks are not part of the HeatSafe analysis. "
    "HeatSafe only provides relative heat-risk diagnostics on the frozen observational "
    "artifact and cannot substitute other hazard models."
)


def resolve_conversation_grid(text: str, conversation: Any) -> str | None:
    """Resolve anaphora ONLY against an explicit conversation state; never guess."""
    active = getattr(conversation, "active_grid_id", None)
    if active and _re.fullmatch(r"M4B-R-[A-Z0-9-]+", str(active), _re.I):
        return str(active).upper()
    return None
