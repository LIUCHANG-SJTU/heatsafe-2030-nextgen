from __future__ import annotations

from pathlib import Path

import pytest

from app.agent.evidence import EvidenceFact, ToolResult
from app.agent.evidence_ledger import EvidenceLedger
from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.providers.base import ProviderTurn, ToolChoiceMode
from app.agent.providers.mock import MockProvider
from app.agent.query_service import HeatSafeQueryService
from app.agent.renderer import DeterministicGroundedRenderer
from app.agent.schemas import AgentQueryRequest, CompareGridsInput, FilterOperator, GridFilter, QueryGridsInput
from app.agent.semantic_contract import CompareMode, QueryFieldCanonicalizer, SemanticIntentContract, compare_mode
from app.agent.semantic_policy import normalize_compare_arguments, query_completeness_errors, query_intent
from app.agent.tool_capabilities import ToolEvidenceCapabilities
from app.agent.validator import AgentResponseValidator
from app.services.demo_repository import DemoRepository


PROJECT = Path(__file__).resolve().parents[2]
REPOSITORY = DemoRepository(PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json")


def service() -> HeatSafeQueryService:
    return HeatSafeQueryService(REPOSITORY)


def _selected_and_rank_two() -> tuple[str, str]:
    query_service = service()
    return query_service.resolve_hotspot_rank(1), query_service.resolve_hotspot_rank(2)


def test_selected_vs_ranked_compare_resolves_ranked_grid() -> None:
    selected, rank_two = _selected_and_rank_two()
    normalized, changed = normalize_compare_arguments(
        {"grid_ids": ["selected", "second-ranked hotspot"]},
        AgentQueryRequest(
            messages=[{"role": "user", "content": "跟风险排名第二的格网比一下"}],
            context={"selected_grid_id": selected},
        ),
        "跟风险排名第二的格网比一下",
        service(),
    )
    assert changed is True
    assert normalized["grid_ids"] == [selected, rank_two]


def test_selected_vs_ranked_compare_uses_exact_two_grid_ids() -> None:
    selected, rank_two = _selected_and_rank_two()
    third = service().resolve_hotspot_rank(3)
    normalized, _ = normalize_compare_arguments(
        {"grid_ids": [selected, third, rank_two]},
        AgentQueryRequest(
            messages=[{"role": "user", "content": "这个格子和排名第二的热点差多少"}],
            context={"selected_grid_id": selected},
        ),
        "这个格子和排名第二的热点差多少",
        service(),
    )
    assert normalized["grid_ids"] == [selected, rank_two]


def test_rank_resolution_alone_does_not_terminate_compare_intent() -> None:
    selected, rank_two = _selected_and_rank_two()
    contract = SemanticIntentContract()
    requirement = contract.identify(
        "把当前格网和风险排名第二的格网比较一下",
        selected_grid_id=selected,
        ranked_grid_id=rank_two,
    )
    completeness = contract.evaluate(requirement, service().hotspots(3).evidence)
    assert requirement.intent == "SELECTED_VS_RANKED_COMPARE"
    assert completeness.status == "FAIL_INCOMPLETE"
    assert "risk_delta" in completeness.missing_slots


def test_compare_completion_is_capability_derived_not_case_driven() -> None:
    selected, rank_two = _selected_and_rank_two()
    contract = SemanticIntentContract()
    requirement = contract.identify(
        "compare the selected grid with the second-ranked hotspot",
        selected_grid_id=selected,
        ranked_grid_id=rank_two,
    )
    missing = contract.evaluate(requirement, service().hotspots(3).evidence).missing_slots
    assert ToolEvidenceCapabilities().tools_covering_all(missing) == ["compare_grids"]


@pytest.mark.anyio
async def test_compare_completion_uses_registry_filtered_required_tool() -> None:
    selected, rank_two = _selected_and_rank_two()
    provider: MockProvider

    def scripted(messages, tools, metadata):
        tool_names = {item["function"]["name"] for item in tools}
        if len(provider.calls) == 1:
            assert metadata["tool_choice_mode"] == ToolChoiceMode.AUTO
            return ProviderTurn(tool_calls=[{
                "id": "rank-resolution",
                "name": "list_hotspots",
                "arguments": {"limit": 3},
            }])
        assert metadata["tool_choice_mode"] == ToolChoiceMode.REQUIRED
        assert "tool_choice" not in metadata
        assert tool_names == {"compare_grids"}
        return ProviderTurn(tool_calls=[{
            "id": "pairwise-completion",
            "name": "compare_grids",
            "arguments": {"grid_ids": ["selected", "second"]},
        }])

    provider = MockProvider(scripted)
    response = await GroundedAgent(service(), provider=provider).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "把我现在选中的格网和风险排名第二的格网比较一下，主要差在哪里？"}],
        context={"selected_grid_id": selected},
    ))
    assert len(provider.calls) == 2
    assert response.qualification.semantic_completion_used is True
    assert response.qualification.semantic_completion_candidate_tools == ["compare_grids"]
    assert response.qualification.semantic_completion_selected_tool == "compare_grids"
    assert response.qualification.semantic_completion_tool_choice_mode == "REQUIRED"
    compared = {item["grid_id"] for item in response.evidence if item["metric"] == "comparison_grid"}
    assert compared == {selected, rank_two}
    assert response.validation.status == "PASS"


def test_compare_renderer_identifies_selected_and_ranked_grid() -> None:
    selected, rank_two = _selected_and_rank_two()
    result = EvidenceLedger().append(service().compare(CompareGridsInput(grid_ids=[selected, rank_two])))
    answer = DeterministicGroundedRenderer().render(
        result,
        "把我现在选中的格网和风险排名第二的格网比较一下",
        selected,
    )
    assert f"当前选择格网 {selected}" in answer
    assert f"风险排名第二格网 {rank_two}" in answer
    assert AgentResponseValidator().validate(answer, result.evidence).status == "PASS"


@pytest.mark.anyio
async def test_missing_selected_grid_does_not_fabricate_comparison() -> None:
    provider = MockProvider([
        ProviderTurn(tool_calls=[{"id": "summary", "name": "get_demo_summary", "arguments": {}}]),
    ])
    response = await GroundedAgent(service(), provider=provider).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "把我现在选中的格网和风险排名第二的格网比较一下"}],
    ))
    assert "当前没有选中格网" in response.answer
    assert not any(item["metric"] == "risk_delta" for item in response.evidence)
    assert response.validation.status == "PASS"


def test_set_comparison_semantics_remain_unchanged() -> None:
    assert compare_mode("这些热点里哪个人口最多？") == CompareMode.SET
    assert compare_mode("当前格网和风险排名第二的格网比较") == CompareMode.PAIRWISE


def _filter_signature(prompt: str) -> set[tuple[str, str, object]]:
    intent = query_intent(prompt, service())
    return {(item.field, item.op.value, item.value) for item in intent.filters}


def test_populated_land_semantics_require_land_and_positive_population() -> None:
    assert _filter_signature("只看真正有人居住的陆地网格") == {
        ("analysis_status", "eq", "ANALYZABLE_LAND"),
        ("population_total", "gt", 0),
    }


def test_high_lst_semantics_use_existing_p75() -> None:
    query_service = service()
    intent = query_intent("帮我找一下地表温度相对比较高的可分析网格", query_service)
    assert {(item.field, item.op.value) for item in intent.filters} == {
        ("analysis_status", "eq"),
        ("lst_median_c", "gte"),
    }
    threshold = next(item.value for item in intent.filters if item.field == "lst_median_c")
    assert threshold == pytest.approx(query_service.relative_threshold("lst_median_c", 0.75))


def test_high_exposure_good_green_requires_both_relative_conditions() -> None:
    query_service = service()
    intent = query_intent("哪些地方人口暴露比较高，但绿地条件又相对不错？", query_service)
    filters = {item.field: item for item in intent.filters}
    assert set(filters) == {"analysis_status", "exposure_score", "green_fraction_land"}
    assert filters["analysis_status"].value == "ANALYZABLE_LAND"
    assert filters["exposure_score"].value == pytest.approx(0.75)
    assert filters["green_fraction_land"].value == pytest.approx(
        query_service.relative_threshold("green_fraction_land", 0.75)
    )


def test_population_descending_semantics_require_sort() -> None:
    intent = query_intent("把可分析区域按人口从多到少排一下", service())
    assert {(item.field, item.op.value, item.value) for item in intent.filters} == {
        ("analysis_status", "eq", "ANALYZABLE_LAND"),
    }
    assert intent.sort_by == "population_total"
    assert intent.sort_order == "desc"


def test_query_completeness_rejects_missing_explicit_filter() -> None:
    intent = query_intent("只看有居民的非水域网格", service())
    incomplete = QueryGridsInput(filters=[
        GridFilter(field="population_total", op=FilterOperator.GT, value=0),
    ])
    errors = query_completeness_errors(incomplete, intent)
    assert any("ANALYZABLE_LAND" in error for error in errors)


def test_query_completeness_rejects_missing_requested_sort() -> None:
    intent = query_intent("人口最多的排前面", service())
    incomplete = QueryGridsInput(sort_by="risk_score", sort_order="desc")
    assert query_completeness_errors(incomplete, intent) == [
        "missing required query sort: population_total desc"
    ]


def _population_sorted_query_result():
    query_service = service()
    intent = query_intent("把可分析区域按人口从多到少排一下", query_service)
    request = QueryGridsInput(
        filters=list(intent.filters),
        sort_by=intent.sort_by or "risk_score",
        sort_order=intent.sort_order or "desc",
        limit=5,
    )
    return EvidenceLedger().append(query_service.query(request))


def test_query_renderer_displays_requested_population_sort_metric() -> None:
    result = _population_sorted_query_result()
    answer = DeterministicGroundedRenderer().render(result, "把可分析区域按人口从多到少排一下")
    for row in result.data[:3]:
        population = next(
            item for item in result.evidence
            if item.metric == "population_total" and item.grid_id == row["grid_id"]
        )
        assert f"人口约 {round(float(population.value)):,} 人" in answer


def test_query_renderer_uses_grounded_sort_metric_evidence() -> None:
    result = _population_sorted_query_result()
    answer = DeterministicGroundedRenderer().render(result, "人口从高到低")
    sort_fact = next(item for item in result.evidence if item.metric == "query_sort")
    assert f"[{sort_fact.evidence_id}]" in answer
    for row in result.data[:3]:
        population = next(
            item for item in result.evidence
            if item.metric == "population_total" and item.grid_id == row["grid_id"]
        )
        assert f"[{population.evidence_id}]" in answer
    assert AgentResponseValidator().validate(answer, result.evidence).status == "PASS"


def test_unknown_query_field_still_fails_closed() -> None:
    arguments, changes = QueryFieldCanonicalizer().canonicalize({
        "filters": [{"field": "not_a_heat_metric", "op": "gte", "value": 1}],
    })
    assert changes == []
    with pytest.raises(ValueError, match="field is not queryable"):
        QueryGridsInput.model_validate(arguments)


def test_existing_query_semantics_remain_compatible() -> None:
    assert query_intent("找出高暴露但绿地条件较好的区域。", service()).constrained is True
    assert query_intent("筛选 LST 较高区域", service()).constrained is True
    assert query_intent("按人口排序格网", service()).sort_by == "population_total"


@pytest.mark.anyio
async def test_query_wrong_initial_tool_enters_capability_completion() -> None:
    query_service = service()
    intent = query_intent("帮我找地表温度较高的可分析网格", query_service)
    provider: MockProvider

    def scripted(messages, tools, metadata):
        names = {item["function"]["name"] for item in tools}
        if len(provider.calls) == 1:
            return ProviderTurn(tool_calls=[{"id": "summary-first", "name": "get_demo_summary", "arguments": {}}])
        assert metadata["tool_choice_mode"] == ToolChoiceMode.REQUIRED
        assert names == {"query_grids"}
        return ProviderTurn(tool_calls=[{
            "id": "query-completion",
            "name": "query_grids",
            "arguments": {
                "filters": [item.model_dump(mode="json") for item in intent.filters],
                "limit": 5,
            },
        }])

    provider = MockProvider(scripted)
    response = await GroundedAgent(query_service, provider=provider).answer(AgentQueryRequest(
        messages=[{"role": "user", "content": "帮我找地表温度较高的可分析网格"}],
    ))
    assert len(provider.calls) == 2
    assert response.qualification.semantic_completion_candidate_tools == ["query_grids"]
    assert response.qualification.semantic_completion_selected_tool == "query_grids"
    assert response.qualification.semantic_contract_status == "PASS"
    assert response.validation.status == "PASS"


def test_hotspot_population_max_detects_set_level_intent() -> None:
    requirement = SemanticIntentContract().identify("Top hotspots 中人口最大的是哪个？")
    assert requirement.intent == "HOTSPOT_POPULATION_MAX"
    assert requirement.required == ("hotspot_rank", "population_total")
    assert requirement.binding == "HOTSPOT_POPULATION_GRID_BINDING"


def test_hotspot_population_max_does_not_force_pairwise_compare() -> None:
    prompt = "最高风险区域里面，哪一格人口最多？"
    assert compare_mode(prompt) == CompareMode.SET
    assert SemanticIntentContract().identify(prompt).intent == "HOTSPOT_POPULATION_MAX"


def test_hotspot_population_max_uses_returned_hotspot_set() -> None:
    result = EvidenceLedger().append(service().hotspots(4))
    answer = DeterministicGroundedRenderer().render(result, "这些热点里哪个人口最多？")
    returned_ids = {row["grid_id"] for row in result.data}
    assert all(grid_id in answer for grid_id in returned_ids)
    assert not any(grid["grid_id"] in answer for grid in list(REPOSITORY.iter_grids()) if grid["grid_id"] not in returned_ids)


def test_hotspot_population_evidence_is_grid_bound() -> None:
    contract = SemanticIntentContract()
    requirement = contract.identify("这些热点中人口最大的是哪个？")
    evidence = [
        EvidenceFact(metric="hotspot_rank", label="rank", value=1, grid_id="GRID-A", source_component="RISK_MODEL", source_ref="test"),
        EvidenceFact(metric="hotspot_rank", label="rank", value=2, grid_id="GRID-B", source_component="RISK_MODEL", source_ref="test"),
        EvidenceFact(metric="population_total", label="population", value=20, grid_id="GRID-A", source_component="WORLDPOP", source_ref="test"),
        EvidenceFact(metric="population_total", label="population", value=30, grid_id="GRID-X", source_component="WORLDPOP", source_ref="test"),
    ]
    completeness = contract.evaluate(requirement, evidence)
    assert completeness.status == "FAIL_INCOMPLETE"
    assert completeness.missing_slots == ("binding:hotspot_rank_to_population_total",)


def test_hotspot_population_max_selects_correct_grid() -> None:
    result = EvidenceLedger().append(service().hotspots(5))
    populations = [item for item in result.evidence if item.metric == "population_total"]
    maximum = max(populations, key=lambda item: float(item.value))
    answer = DeterministicGroundedRenderer().render(result, "前面的高风险热点中哪一个人口最多？")
    assert f"人口最多的是格网 {maximum.grid_id}" in answer
    assert f"人口约 {round(float(maximum.value)):,} 人 [{maximum.evidence_id}]" in answer


def test_hotspot_population_max_handles_ties_deterministically() -> None:
    assigned = EvidenceLedger().append(service().hotspots(3))
    population_facts = [item for item in assigned.evidence if item.metric == "population_total"]
    tied_ids = [population_facts[0].grid_id, population_facts[1].grid_id]
    tied_evidence = [
        item.model_copy(update={"value": 9999}) if item.metric == "population_total" and item.grid_id in tied_ids else item
        for item in assigned.evidence
    ]
    tied = ToolResult(
        tool_name=assigned.tool_name,
        data=assigned.data,
        evidence=tied_evidence,
        result_count=assigned.result_count,
    )
    answer = DeterministicGroundedRenderer().render(tied, "这些热点里哪个人口最多？")
    assert "并列人口最多" in answer
    assert tied_ids[0] in answer and tied_ids[1] in answer
    assert answer.index(tied_ids[0]) < answer.index(tied_ids[1])


def test_hotspot_population_max_renderer_cites_population_evidence() -> None:
    result = EvidenceLedger().append(service().hotspots(3))
    answer = DeterministicGroundedRenderer().render(result, "这些热点中人口最多的是哪个？")
    for population in (item for item in result.evidence if item.metric == "population_total"):
        assert f"[{population.evidence_id}]" in answer
    assert AgentResponseValidator().validate(answer, result.evidence).status == "PASS"


def test_hotspot_population_max_does_not_claim_citywide_maximum() -> None:
    result = EvidenceLedger().append(service().hotspots(3))
    answer = DeterministicGroundedRenderer().render(result, "Top hotspots 中人口最大的是哪个？")
    assert "当前返回的高风险热点集合" in answer
    assert "杭州人口最多" not in answer
    assert "全市人口最多" not in answer
