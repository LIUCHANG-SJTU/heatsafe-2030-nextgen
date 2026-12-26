from __future__ import annotations

import inspect

import numpy as np
import pytest
from pydantic import ValidationError
from shapely.geometry import shape
from shapely.ops import unary_union

from app.tools.demo_aoi.geometry import build_search_geometry
from app.tools.demo_aoi.population import (
    DemoSelectionInput,
    PopulationCandidateMetrics,
    PopulationCellObservation,
    apply_relative_population_gate,
    assign_pareto_fronts,
    build_population_screening_cells,
    deduplicate_population_cells,
    rank_and_select_demo_aois,
    spearman_or_none,
    summarize_population_candidate,
    validate_population_grid,
    vulnerability_composition,
)
from app.tools.demo_aoi.population_pipeline import (
    M4BPopulationPipeline,
    M4BPopulationPipelineInputs,
    audit_completed_population_cache,
)
from app.tools.worldpop import WorldPopEndpoint, WorldPopQuery, request_hash
from app.tools.worldpop.api_backend import WorldPopAPIBackend
from app.tools.worldpop.cache import RequestBudget, RequestBudgetExceeded, WorldPopCache
from app.tools.worldpop.provenance import WorldPopApiProvenance


def _candidate(candidate_id: str = "candidate", west: float = 0, south: float = 0) -> dict:
    return {
        "candidate_id": candidate_id,
        "bounds_projected": [west, south, west + 5000, south + 5000],
    }


def _cells(candidate_id: str = "candidate", west: float = 0, south: float = 0):
    return build_population_screening_cells(
        _candidate(candidate_id, west, south), build_search_geometry().projected_crs
    )


def _observation(index: int, total: float, vulnerability: float) -> PopulationCellObservation:
    return PopulationCellObservation(
        candidate_id="candidate",
        grid_id=f"cell-{index}",
        row=index // 5,
        column=index % 5,
        geometry_wgs84={"type": "Polygon", "coordinates": []},
        population_total=total,
        population_age_0_14=total * 0.2,
        population_age_65_plus=total * 0.1,
        populated=total >= 1,
        elderly_share=vulnerability,
        child_share=vulnerability,
        vulnerability_share_raw=vulnerability,
        population_composition_status="POPULATED" if total > 0 else "NO_POPULATION",
        task_id="task",
        request_hash="hash",
        raw_response_path="response.json",
        data_source="WorldPop API",
    )


def _metrics(candidate_id: str, density: float, fraction: float = 1) -> PopulationCandidateMetrics:
    observations = [_observation(index, 100 + index, 0.1 + index / 1000) for index in range(25)]
    return PopulationCandidateMetrics(
        candidate_id=candidate_id,
        population_total_cells=density * 25,
        population_whole_area=density * 25,
        population_density_per_km2=density,
        population_p10=1,
        population_p50=2,
        population_p90=3,
        population_log_spread=1,
        populated_cell_count=round(fraction * 25),
        populated_cell_fraction=fraction,
        vulnerability_share_p10=0.1,
        vulnerability_share_p50=0.2,
        vulnerability_share_p90=0.3,
        vulnerability_share_spread=0.2,
        spearman_exposure_vulnerability_all=0.2,
        spearman_exposure_vulnerability_populated=0.1,
        correlation_status="PASS",
        population_conservation_relative_error=0,
        final_population_eligible=fraction >= 0.8,
        rejection_reasons=[] if fraction >= 0.8 else ["LOW_POPULATED_FRACTION"],
        cells=observations,
    )


def _selection(
    candidate_id: str,
    population: float,
    thermal: float,
    vegetation: float,
    vulnerability: float,
    **updates,
) -> DemoSelectionInput:
    values = {
        "candidate_id": candidate_id,
        "population_density_per_km2": population,
        "lst_p90_p10_spread_c": thermal,
        "green_p90_p10_spread": vegetation,
        "vulnerability_share_spread": vulnerability,
        "populated_cell_fraction": 1,
        "water_fraction": 0.01,
        "landsat_valid_fraction": 1,
        "sentinel_valid_fraction": 1,
        "satellite_balance_score": 0.5,
    }
    values.update(updates)
    return DemoSelectionInput(**values)


def test_m4b_population_grid_25_cells() -> None:
    assert len(_cells()) == 25


def test_m4b_population_cell_exact_1km() -> None:
    for cell in _cells():
        west, south, east, north = shape(cell.geometry_projected).bounds
        assert east - west == 1000
        assert north - south == 1000


def test_m4b_population_grid_no_gap() -> None:
    polygons = [shape(cell.geometry_projected) for cell in _cells()]
    assert unary_union(polygons).area == 25_000_000


def test_m4b_population_grid_no_overlap() -> None:
    polygons = [shape(cell.geometry_projected) for cell in _cells()]
    assert sum(polygon.area for polygon in polygons) == unary_union(polygons).area


def test_m4b_population_grid_area() -> None:
    cells = _cells()
    validate_population_grid(cells)
    assert sum(cell.area_m2 for cell in cells) == 25_000_000


def test_m4b_population_geometry_dedup() -> None:
    logical = [*_cells("a"), *_cells("b")]
    grouped = deduplicate_population_cells(logical)
    assert len(logical) == 50
    assert len(grouped) == 25
    assert all(len(group) == 2 for group in grouped.values())


def test_m4b_worldpop_uses_m1_backend() -> None:
    source = inspect.getsource(M4BPopulationPipeline.__init__)
    assert "WorldPopAPIBackend" in source
    assert M4BPopulationPipeline.__module__.endswith("population_pipeline")
    assert hasattr(WorldPopAPIBackend, "fetch_grid")


def test_m4b_worldpop_request_budget(tmp_path) -> None:
    budget = RequestBudget(tmp_path / "budget.json", 1)
    budget.consume()
    with pytest.raises(RequestBudgetExceeded):
        budget.consume()


def test_m4b_worldpop_checkpoint_resume(tmp_path) -> None:
    cache = WorldPopCache(tmp_path / "cache")
    path = cache.manifests / "m4b_checkpoint.json"
    cache.write_json(path, {"completed_geometry_keys": ["abc"]})
    assert WorldPopCache(tmp_path / "cache").read_json(path)["completed_geometry_keys"] == ["abc"]


def test_m4b_resume_completed_cells_requires_zero_network(tmp_path) -> None:
    search = build_search_geometry()
    candidates = [
        _candidate(f"candidate-{index}", west=index * 5000)
        for index in range(8)
    ]
    logical_cells = [
        cell
        for candidate in candidates
        for cell in build_population_screening_cells(candidate, search.projected_crs)
    ]
    grouped = deduplicate_population_cells(logical_cells)
    completed = sorted(grouped)[:182]
    cache = WorldPopCache(tmp_path / "cache")
    for geometry_key in completed:
        representative = grouped[geometry_key][0]
        key = request_hash(
            WorldPopQuery(
                endpoint=WorldPopEndpoint.AGESEX,
                geojson=representative.geometry_wgs84,
                year=2026,
                resolution="100m",
                sex="both",
            )
        )
        cache.write_json(
            cache.response_path(key),
            {
                "task_id": f"task-{geometry_key}",
                "retrieved_at": "2026-08-25T00:00:00Z",
                "result": {},
            },
        )
    audit = audit_completed_population_cache(
        candidates, search.projected_crs, completed, cache
    )
    assert audit["completed_cache_hits"] == 182
    assert audit["completed_network_submissions"] == 0
    assert len(audit["pending_geometry_keys"]) == 18


def test_m4b_worldpop_no_fixture_fallback() -> None:
    source = inspect.getsource(M4BPopulationPipeline)
    assert 'data_mode="FIXTURE"' not in source
    assert "generate_fixture" not in source
    assert "FixtureBackend" not in source


def test_m4b_worldpop_provenance() -> None:
    assert WorldPopApiProvenance.model_fields["source_type"].default == "api"
    assert "no asserted mapping" in WorldPopApiProvenance.model_fields["provenance_note"].default.lower()


def test_m4b_population_density() -> None:
    result = summarize_population_candidate(
        "candidate", [_observation(i, 100, 0.1 + i / 1000) for i in range(25)], 2500
    )
    assert result.population_density_per_km2 == 100


def test_m4b_populated_cell_threshold_and_fraction() -> None:
    cells = [_observation(i, 0.99 if i < 5 else 1, 0.1 + i / 1000) for i in range(25)]
    for cell in cells:
        cell.populated = cell.population_total >= 1
    result = summarize_population_candidate("candidate", cells, 20)
    assert result.populated_cell_count == 20
    assert result.populated_cell_fraction == 0.8


def test_m4b_population_log_spread() -> None:
    result = summarize_population_candidate(
        "candidate", [_observation(i, i + 1, 0.1 + i / 1000) for i in range(25)], 325
    )
    assert result.population_log_spread > 0


def test_m4b_population_conservation_error() -> None:
    result = summarize_population_candidate(
        "candidate", [_observation(i, 4, 0.1 + i / 1000) for i in range(25)], 80
    )
    assert result.population_conservation_relative_error == pytest.approx(0.25)


def test_m4b_age_share_and_vulnerability_formula() -> None:
    elderly, child, vulnerability, status = vulnerability_composition(100, 20, 10)
    assert (elderly, child, status) == (0.1, 0.2, "POPULATED")
    assert vulnerability == pytest.approx(0.13)


def test_m4b_zero_population_vulnerability() -> None:
    assert vulnerability_composition(0, 0, 0) == (0, 0, 0, "NO_POPULATION")


def test_m4b_vulnerability_spread_populated_only() -> None:
    cells = [_observation(0, 0, 0.9)] + [
        _observation(i, 10, 0.1 + i / 1000) for i in range(1, 25)
    ]
    result = summarize_population_candidate("candidate", cells, 240)
    assert result.vulnerability_share_p90 < 0.2


def test_m4b_correlation_all_and_populated_only() -> None:
    cells = [_observation(i, i + 1, 0.3 - i / 1000) for i in range(25)]
    result = summarize_population_candidate("candidate", cells, 325)
    assert result.spearman_exposure_vulnerability_all == pytest.approx(-1)
    assert result.spearman_exposure_vulnerability_populated == pytest.approx(-1)


def test_m4b_constant_correlation_returns_null() -> None:
    assert spearman_or_none([1, 2, 3], [1, 1, 1]) is None


def test_m4b_small_sample_correlation_returns_null() -> None:
    assert spearman_or_none([1, 2], [2, 1]) is None


def test_m4b_population_quartile_gate() -> None:
    candidates, applied = apply_relative_population_gate(
        [_metrics(f"c{i}", i) for i in range(8)]
    )
    assert applied
    assert sum(candidate.final_population_eligible for candidate in candidates) == 6


def test_m4b_population_quartile_gate_skipped_when_small_pool() -> None:
    candidates, applied = apply_relative_population_gate(
        [_metrics(f"c{i}", i) for i in range(3)]
    )
    assert not applied
    assert all(candidate.final_population_eligible for candidate in candidates)


def test_m4b_pareto_dominance_and_fronts() -> None:
    fronts = assign_pareto_fronts(np.asarray([[1, 1], [0, 1], [0, 0]], dtype=float))
    assert fronts == [1, 2, 3]


def test_m4b_demo_balance_maximin_and_primary_front1() -> None:
    _, top3 = rank_and_select_demo_aois(
        [
            _selection("balanced", 2, 2, 2, 2),
            _selection("spiky", 3, 3, 3, 1),
            _selection("low", 1, 1, 1, 3),
        ]
    )
    assert top3[0].candidate_id == "balanced"
    assert top3[0].pareto_front == 1
    assert top3[0].demo_balance_score == min(
        top3[0].population_rank,
        top3[0].thermal_rank,
        top3[0].vegetation_rank,
        top3[0].vulnerability_rank,
    )


def test_m4b_primary_tiebreak_and_top3() -> None:
    _, top3 = rank_and_select_demo_aois(
        [
            _selection("more-water", 1, 1, 1, 1, water_fraction=0.1),
            _selection("less-water", 1, 1, 1, 1, water_fraction=0.01),
            _selection("third", 1, 1, 1, 1, water_fraction=0.2),
            _selection("fourth", 1, 1, 1, 1, water_fraction=0.3),
        ]
    )
    assert [candidate.candidate_id for candidate in top3] == [
        "less-water",
        "more-water",
        "third",
    ]


def test_m4b_selection_independent_of_risk() -> None:
    with pytest.raises(ValidationError):
        DemoSelectionInput(**_selection("a", 1, 1, 1, 1).model_dump(), risk_score=100)


def test_m4b_population_pipeline_input_forbids_risk() -> None:
    with pytest.raises(ValidationError):
        M4BPopulationPipelineInputs(
            satellite_top8_path="top8.json", risk_score=[100]
        )
