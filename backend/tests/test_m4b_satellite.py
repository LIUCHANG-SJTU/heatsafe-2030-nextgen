from __future__ import annotations

import inspect
from datetime import UTC, datetime

import numpy as np
import pytest
from pydantic import ValidationError
from shapely.geometry import box, mapping, shape

from app.models.landsat import CoverageQuality, coverage_quality
from app.tools.demo_aoi.geometry import (
    build_refinement_candidates,
    build_search_geometry,
    build_temporary_analysis_cells,
)
from app.tools.demo_aoi.satellite import (
    LandsatCandidateMetrics,
    SatelliteScreeningResult,
    SentinelCandidateMetrics,
    candidate_valid_fraction,
    finite_quantiles,
    green_saturation_fraction,
    rank_satellite_candidates,
    select_satellite_top8,
    select_top_base_for_refinement,
)
from app.tools.demo_aoi.satellite_pipeline import (
    M4BSatellitePipeline,
    SatellitePipelineInputs,
    SentinelItemRaster,
    sentinel_search_windows,
)
from app.tools.sentinel2.aggregation import GREEN_NDVI_THRESHOLD, aggregate_vegetation


ACQUISITION = datetime(2026, 7, 31, 2, 31, 22, tzinfo=UTC)


def _landsat(valid: float = 1, spread: float = 4) -> LandsatCandidateMetrics:
    reasons = [] if valid >= 0.9 else ["LOW_LANDSAT_QA"]
    return LandsatCandidateMetrics(
        scene_id="landsat-scene",
        acquisition_time=ACQUISITION,
        scene_coverage_fraction=1,
        valid_fraction=valid,
        high_quality_cell_count=round(valid * 400),
        medium_quality_cell_count=0,
        low_quality_cell_count=0,
        insufficient_cell_count=400 - round(valid * 400),
        lst_candidate_median_c=35,
        lst_p10_c=33,
        lst_p25_c=34,
        lst_p50_c=35,
        lst_p75_c=36,
        lst_p90_c=33 + spread,
        lst_iqr_c=2,
        lst_p90_p10_spread_c=spread,
        eligible=not reasons,
        rejection_reasons=reasons,
    )


def _sentinel(
    valid: float = 1,
    water: float = 0.05,
    ndvi_spread: float = 0.4,
    green_spread: float = 0.5,
    saturation: float = 0.1,
) -> SentinelCandidateMetrics:
    reasons = []
    if valid < 0.9:
        reasons.append("LOW_SENTINEL_QA")
    if water > 0.25:
        reasons.append("WATER_DOMINATED")
    return SentinelCandidateMetrics(
        selection_method="SINGLE_SCENE",
        scene_ids=["sentinel-scene"],
        acquisition_times=[ACQUISITION],
        minimum_time_difference_days=0,
        maximum_time_difference_days=0,
        valid_fraction=valid,
        water_fraction=water,
        ndvi_p10=0.2,
        ndvi_p50=0.4,
        ndvi_p90=0.2 + ndvi_spread,
        ndvi_p90_p10_spread=ndvi_spread,
        green_p10=0.1,
        green_p50=0.4,
        green_p90=0.1 + green_spread,
        green_p90_p10_spread=green_spread,
        green_saturation_fraction=saturation,
        eligible=not reasons,
        rejection_reasons=reasons,
    )


def _result(
    candidate_id: str,
    *,
    lst: float = 4,
    green: float = 0.5,
    ndvi: float = 0.4,
    saturation: float = 0.1,
    valid: float = 1,
    water: float = 0.05,
) -> SatelliteScreeningResult:
    landsat = _landsat(valid, lst)
    sentinel = _sentinel(valid, water, ndvi, green, saturation)
    reasons = [*landsat.rejection_reasons, *sentinel.rejection_reasons]
    return SatelliteScreeningResult(
        candidate_id=candidate_id,
        phase="BASE",
        source_candidate_ids=[candidate_id],
        centroid_lon=120,
        centroid_lat=30,
        bbox_wgs84=(119.9, 29.9, 120.1, 30.1),
        bounds_projected=(0, 0, 5000, 5000),
        landsat=landsat,
        sentinel=sentinel,
        satellite_eligible=not reasons,
        rejection_reasons=reasons,
    )


def test_m4b_landsat_scene_coverage() -> None:
    search = build_search_geometry()
    candidate = search.candidates[0]
    from app.tools.demo_aoi.satellite_pipeline import scene_coverage_fraction

    assert scene_coverage_fraction(candidate, candidate.geometry_wgs84) == pytest.approx(1)


def test_m4b_temporary_grid_400_cells() -> None:
    candidate = build_search_geometry().candidates[0]
    cells = build_temporary_analysis_cells(candidate)
    assert len(cells) == 400
    assert len({cell.grid_id for cell in cells}) == 400
    assert sum(cell.area_m2 for cell in cells) == 25_000_000
    assert shape(cells[0].geometry_projected).bounds[2] - shape(
        cells[0].geometry_projected
    ).bounds[0] == 250


def test_m4b_landsat_candidate_valid_fraction() -> None:
    flags = ["HIGH"] * 200 + ["MEDIUM"] * 160 + ["LOW"] * 40
    assert candidate_valid_fraction(flags) == pytest.approx(0.9)
    assert {quality: flags.count(quality) for quality in CoverageQuality}[
        CoverageQuality.HIGH
    ] == 200


def test_m4b_landsat_qa_gate() -> None:
    assert _landsat(0.9).eligible
    assert _landsat(0.899).rejection_reasons == ["LOW_LANDSAT_QA"]


def test_m4b_landsat_quantiles() -> None:
    quantiles = finite_quantiles([1, 2, 3, 4, 5])
    assert quantiles["p50"] == 3


def test_m4b_landsat_spread() -> None:
    quantiles = finite_quantiles([1, 2, 3, 4, 5])
    assert quantiles["p90"] - quantiles["p10"] == pytest.approx(3.2)


def test_m4b_landsat_screen_reuses_m2_semantics() -> None:
    flags = [coverage_quality(value).value for value in (0.8, 0.5, 0.2, 0.19)]
    assert flags == ["HIGH", "MEDIUM", "LOW", "INSUFFICIENT"]
    assert candidate_valid_fraction(flags) == 0.5


def test_m4b_sentinel_search_window() -> None:
    windows = sentinel_search_windows(ACQUISITION)
    assert windows["initial"] == ("2026-07-21", "2026-08-10")
    assert windows["extended"] == ("2026-07-01", "2026-08-30")


def _fake_item(scene_id: str, geometry: dict, timestamp: str = "2026-07-31T02:35:51Z") -> dict:
    return {
        "id": scene_id,
        "geometry": geometry,
        "properties": {"datetime": timestamp, "eo:cloud_cover": 1},
    }


def test_m4b_sentinel_single_scene_selection(tmp_path) -> None:
    pipeline = M4BSatellitePipeline(tmp_path)
    candidate = pipeline.search.candidates[14]
    item = _fake_item("single", candidate.geometry_wgs84)
    pipeline.event = {"landsat_acquisition_time": ACQUISITION.isoformat()}
    pipeline.sentinel_item_rasters["single"] = SentinelItemRaster(
        item=item,
        acquisition=datetime(2026, 7, 31, 2, 35, 51, tzinfo=UTC),
        scl=np.full(pipeline.analysis.shape, 4, dtype=np.uint8),
        footprint_projected=shape(candidate.geometry_projected),
    )
    choice = pipeline._choice_from_items(candidate, [item], extended=False)
    assert choice is not None
    assert choice.method == "SINGLE_SCENE"
    assert [value["id"] for value in choice.items] == ["single"]


def test_m4b_sentinel_tile_mosaic(tmp_path) -> None:
    pipeline = M4BSatellitePipeline(tmp_path)
    candidate = pipeline.search.candidates[14]
    west, south, east, north = candidate.bounds_projected
    left = box(west, south, (west + east) / 2, north)
    right = box((west + east) / 2, south, east, north)
    items = [_fake_item("left", mapping(left)), _fake_item("right", mapping(right))]
    pipeline.event = {"landsat_acquisition_time": ACQUISITION.isoformat()}
    for item, footprint in zip(items, (left, right), strict=True):
        pipeline.sentinel_item_rasters[item["id"]] = SentinelItemRaster(
            item=item,
            acquisition=datetime(2026, 7, 31, 2, 35, 51, tzinfo=UTC),
            scl=np.full(pipeline.analysis.shape, 4, dtype=np.uint8),
            footprint_projected=footprint,
        )
    choice = pipeline._choice_from_items(candidate, items, extended=False)
    assert choice is not None
    assert choice.method == "SAME_DATE_TILE_MOSAIC"
    assert len(choice.items) == 2


def test_m4b_sentinel_extended_window() -> None:
    assert "EXTENDED_WINDOW_SINGLE_SCENE" in SentinelCandidateMetrics.model_fields[
        "selection_method"
    ].annotation.__args__


def _seed_composite_items(
    pipeline: M4BSatellitePipeline,
    candidate,
) -> list[dict]:
    first = _fake_item("composite-a", candidate.geometry_wgs84, "2026-07-20T02:35:51Z")
    second = _fake_item("composite-b", candidate.geometry_wgs84, "2026-08-10T02:35:51Z")
    first_scl = np.full(pipeline.analysis.shape, 9, dtype=np.uint8)
    second_scl = np.full(pipeline.analysis.shape, 9, dtype=np.uint8)
    search_west, _, _, search_north = pipeline.analysis.bounds
    west, south, east, north = candidate.bounds_projected
    row_start = round((search_north - north) / 10)
    row_stop = round((search_north - south) / 10)
    column_start = round((west - search_west) / 10)
    column_stop = round((east - search_west) / 10)
    split = (column_start + column_stop) // 2
    first_scl[row_start:row_stop, column_start:split] = 4
    second_scl[row_start:row_stop, split:column_stop] = 4
    for item, scl in ((first, first_scl), (second, second_scl)):
        pipeline.sentinel_item_rasters[item["id"]] = SentinelItemRaster(
            item=item,
            acquisition=datetime.fromisoformat(
                item["properties"]["datetime"].replace("Z", "+00:00")
            ),
            scl=scl,
            footprint_projected=shape(candidate.geometry_projected),
        )
    return [first, second]


def test_m4b_sentinel_composite_is_real_branch(tmp_path) -> None:
    pipeline = M4BSatellitePipeline(tmp_path)
    candidate = pipeline.search.candidates[14]
    pipeline.event = {"landsat_acquisition_time": ACQUISITION.isoformat()}
    pipeline.initial_sentinel_items = []
    pipeline.extended_sentinel_items = _seed_composite_items(pipeline, candidate)
    choice = pipeline._select_sentinel(candidate)
    assert choice.method == "QA_MEDIAN_COMPOSITE"
    assert choice.valid_fraction == pytest.approx(1)


def test_m4b_sentinel_composite_records_sources(tmp_path) -> None:
    pipeline = M4BSatellitePipeline(tmp_path)
    candidate = pipeline.search.candidates[14]
    pipeline.event = {"landsat_acquisition_time": ACQUISITION.isoformat()}
    items = _seed_composite_items(pipeline, candidate)
    choice = pipeline._composite_choice(candidate, items)
    assert choice is not None
    assert [item["id"] for item in choice.items] == ["composite-a", "composite-b"]
    assert len(choice.acquisition_times) == 2


def test_m4b_sentinel_composite_only_after_other_choices_fail(tmp_path) -> None:
    pipeline = M4BSatellitePipeline(tmp_path)
    candidate = pipeline.search.candidates[14]
    pipeline.event = {"landsat_acquisition_time": ACQUISITION.isoformat()}
    high = _fake_item("extended-high", candidate.geometry_wgs84)
    pipeline.sentinel_item_rasters[high["id"]] = SentinelItemRaster(
        item=high,
        acquisition=datetime(2026, 7, 31, 2, 35, 51, tzinfo=UTC),
        scl=np.full(pipeline.analysis.shape, 4, dtype=np.uint8),
        footprint_projected=shape(candidate.geometry_projected),
    )
    pipeline.initial_sentinel_items = []
    pipeline.extended_sentinel_items = [high]
    choice = pipeline._select_sentinel(candidate)
    assert choice.method == "EXTENDED_WINDOW_SINGLE_SCENE"


def test_m4b_sentinel_candidate_valid_fraction() -> None:
    assert candidate_valid_fraction(["HIGH"] * 360 + ["LOW"] * 40) == 0.9


def test_m4b_sentinel_water_gate() -> None:
    assert _sentinel(water=0.25).eligible
    assert _sentinel(water=0.251).rejection_reasons == ["WATER_DOMINATED"]


def test_m4b_green_saturation_fraction() -> None:
    assert green_saturation_fraction([0, 0.04, 0.5, 0.96]) == pytest.approx(0.75)


def test_m4b_ndvi_spread() -> None:
    ndvi = finite_quantiles([0.1, 0.3, 0.8])
    assert ndvi["p90"] - ndvi["p10"] > 0


def test_m4b_green_spread() -> None:
    ndvi = finite_quantiles([0.1, 0.3, 0.8])
    green = finite_quantiles([0.0, 0.4, 1.0])
    assert green["p90"] - green["p10"] > ndvi["p90"] - ndvi["p10"]


def test_m4b_sentinel_screen_reuses_m3a_semantics() -> None:
    assert GREEN_NDVI_THRESHOLD == 0.30
    result = aggregate_vegetation(
        np.array([0.31, np.nan]),
        inside_grid=np.ones(2, dtype=bool),
        observation_valid=np.ones(2, dtype=bool),
        valid_land=np.array([True, False]),
    )
    assert result["green_fraction_grid"] == 0.5


def test_satellite_metric_average_rank() -> None:
    ranked = rank_satellite_candidates(
        [_result("a", lst=1), _result("b", lst=2), _result("c", lst=3)]
    )
    assert [item.lst_spread_rank for item in ranked] == [0, 0.5, 1]


def test_satellite_constant_rank_half() -> None:
    ranked = rank_satellite_candidates(
        [_result("a", lst=1), _result("b", lst=2), _result("c", lst=3)]
    )
    assert all(item.green_spread_rank == 0.5 for item in ranked)


def test_satellite_balance_is_minimum_rank() -> None:
    ranked = rank_satellite_candidates(
        [
            _result("a", lst=1, green=3, ndvi=3, saturation=0),
            _result("b", lst=2, green=2, ndvi=2, saturation=0.5),
            _result("c", lst=3, green=1, ndvi=1, saturation=1),
        ]
    )
    for item in ranked:
        assert item.satellite_balance_score == min(
            item.lst_spread_rank,
            item.green_spread_rank,
            item.ndvi_spread_rank,
            item.non_saturation_rank,
        )


def test_satellite_top5_selection() -> None:
    ranked = rank_satellite_candidates(
        [_result(f"c{index}", lst=index, green=index, ndvi=index) for index in range(7)]
    )
    assert len(select_top_base_for_refinement(ranked)) == 5


def test_refinement_recalculates_metrics() -> None:
    base = rank_satellite_candidates([_result("a", lst=1), _result("b", lst=2)])
    expanded = rank_satellite_candidates(
        [_result("a", lst=1), _result("b", lst=2), _result("refined", lst=3)]
    )
    assert base[1].lst_spread_rank == 1
    assert expanded[1].lst_spread_rank == 0.5


def test_final_ranking_uses_full_candidate_pool() -> None:
    expanded = rank_satellite_candidates(
        [_result("a", lst=1), _result("b", lst=2), _result("refined", lst=3)]
    )
    assert select_satellite_top8(expanded)[0].candidate_id == "refined"


def test_satellite_top8_no_padding() -> None:
    ranked = rank_satellite_candidates([_result("a"), _result("b")])
    assert len(select_satellite_top8(ranked)) == 2
    payload = M4BSatellitePipeline._shortlist_payload(ranked[0])
    assert set(payload["ranks"]) == {
        "lst_spread_rank",
        "green_spread_rank",
        "ndvi_spread_rank",
        "non_saturation_rank",
    }


def test_satellite_selection_does_not_accept_risk_score() -> None:
    payload = _result("a").model_dump()
    with pytest.raises(ValidationError):
        SatelliteScreeningResult.model_validate({**payload, "risk_score": 100})


def test_satellite_selection_does_not_use_population() -> None:
    payload = _result("a").model_dump()
    with pytest.raises(ValidationError):
        SatelliteScreeningResult.model_validate({**payload, "population": 1_000_000})


def test_stage2_to_7_does_not_invoke_worldpop() -> None:
    module_source = inspect.getsource(
        __import__(
            "app.tools.demo_aoi.satellite_pipeline", fromlist=["M4BSatellitePipeline"]
        )
    )
    assert "app.tools.worldpop" not in module_source
    with pytest.raises(ValidationError):
        SatellitePipelineInputs(
            m4a_event_path="event.json",
            geometry_path="geometry.geojson",
            population=100,
        )


def test_refinement_geometry_stays_in_search() -> None:
    search = build_search_geometry()
    refined = build_refinement_candidates([search.candidates[14]], search)
    envelope = shape(search.geometry_projected)
    assert refined
    assert all(envelope.covers(shape(item.geometry_projected)) for item in refined)
