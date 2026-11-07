from __future__ import annotations

import json
from collections.abc import Iterable
from math import floor
from pathlib import Path
from typing import Any

from app.services.demo_repository import DemoRepository

from .evidence import EvidenceFact, ToolResult, fact
from .schemas import CompareGridsInput, FilterOperator, GridFilter, MethodologyTopic, QueryGridsInput


class HeatSafeQueryService:
    """Deterministic, read-only query operations over the M4C1 artifact."""

    def __init__(self, repository: DemoRepository) -> None:
        self.repository = repository
        self._relative_threshold_cache: dict[tuple[str, float], float] = {}

    def relative_threshold(self, field: str, percentile: float) -> float:
        """Return a deterministic linear percentile over frozen analyzable land grids."""
        key = (field, percentile)
        if key in self._relative_threshold_cache:
            return self._relative_threshold_cache[key]
        if percentile < 0 or percentile > 1:
            raise ValueError("percentile must be between 0 and 1")
        values = sorted(
            float(grid[field])
            for grid in self.repository.iter_grids()
            if grid.get("analysis_status") == "ANALYZABLE_LAND" and isinstance(grid.get(field), (int, float))
        )
        if not values:
            raise ValueError(f"no analyzable values for percentile field: {field}")
        position = (len(values) - 1) * percentile
        lower_index = floor(position)
        upper_index = min(lower_index + 1, len(values) - 1)
        fraction = position - lower_index
        threshold = values[lower_index] + (values[upper_index] - values[lower_index]) * fraction
        self._relative_threshold_cache[key] = threshold
        return threshold

    def resolve_hotspot_rank(self, rank: int) -> str:
        if rank < 1:
            raise ValueError("hotspot rank starts at 1")
        rows = self.repository.get_hotspots(rank)
        if len(rows) < rank:
            raise ValueError(f"hotspot rank is unavailable: {rank}")
        grid_id = str(rows[rank - 1]["grid_id"])
        if not self.repository.has_grid(grid_id):
            raise ValueError(f"hotspot rank points to unknown grid: {rank}")
        return grid_id

    def summary(self) -> ToolResult:
        summary = self.repository.get_summary()
        data = {
            "demo_id": summary["demo_id"], "event": summary["aoi"]["event"],
            "aoi": summary["aoi"], "risk_scope": summary["risk_scope"],
            "data_mode": summary["data_mode"], "model_status": summary["model_status"],
            "qa_contract_version": summary["qa_contract_version"], "summary": summary["summary"],
            "methods": summary["methods"], "weights": summary["weights"],
        }
        s = summary["summary"]
        evidence = [
            fact("total_grid_count", "Total grids", s["total_grid_count"], unit="grids"),
            fact("analyzable_land_grid_count", "Analyzable land", s["analyzable_land_grid_count"], unit="grids"),
            fact("water_excluded_grid_count", "Water excluded", s["water_excluded_grid_count"], unit="grids"),
            fact("total_population_est", "Total population", s["total_population_est"], source_component="WORLDPOP", unit="people"),
            fact("temporal_severity_score", "Temporal severity", summary["temporal_context"]["temporal_severity_score"], source_component="ERA5_LAND"),
            fact("risk_scope", "Risk scope", summary["risk_scope"], source_component="RISK_MODEL"),
        ]
        # Append categorical status facts so existing Evidence IDs remain stable.
        evidence.extend([
            fact("data_mode", "Data mode", summary["data_mode"]),
            fact("model_status", "Model status", summary["model_status"], source_component="RISK_MODEL"),
        ])
        return ToolResult(tool_name="get_demo_summary", data=data, evidence=evidence, result_count=1)

    @staticmethod
    def _grid_data(grid: dict[str, Any]) -> dict[str, Any]:
        keys = (
            "grid_id", "analysis_status", "analysis_reasons", "ranking_eligible", "risk_score",
            "risk_percentile_within_aoi", "primary_driver", "population_total", "lst_median_c",
            "ndvi_median_land", "green_fraction_land", "water_fraction_grid", "child_share",
            "elderly_share", "hazard_score", "exposure_score", "vulnerability_score",
            "adaptive_capacity_score", "hazard_contribution_points", "exposure_contribution_points",
            "vulnerability_contribution_points", "adaptive_deficit_contribution_points",
            "landsat_quality_flag", "sentinel_quality_flag", "lst_valid_fraction", "sentinel_valid_fraction",
        )
        return {key: grid.get(key) for key in keys}

    def inspect(self, grid_id: str) -> ToolResult:
        grid = self.repository.get_grid(grid_id)
        data = self._grid_data(grid)
        gid = grid["grid_id"]
        evidence = [
            fact("risk_score", "Risk score", grid.get("risk_score"), grid_id=gid, source_component="RISK_MODEL", unit="/100"),
            fact("risk_percentile_within_aoi", "Risk percentile", grid.get("risk_percentile_within_aoi"), grid_id=gid, source_component="RISK_MODEL"),
            fact("population_total", "Population", grid.get("population_total"), grid_id=gid, source_component="WORLDPOP", unit="people"),
            fact("lst_median_c", "LST median", grid.get("lst_median_c"), grid_id=gid, source_component="LANDSAT_9", unit="°C"),
            fact("green_fraction_land", "Green fraction", grid.get("green_fraction_land"), grid_id=gid, source_component="SENTINEL_2"),
            fact("water_fraction_grid", "Water fraction", grid.get("water_fraction_grid"), grid_id=gid, source_component="SENTINEL_2"),
            fact("elderly_share", "Older adults share", grid.get("elderly_share"), grid_id=gid, source_component="WORLDPOP"),
            fact("child_share", "Children share", grid.get("child_share"), grid_id=gid, source_component="WORLDPOP"),
            fact("hazard_contribution_points", "Hazard contribution", grid.get("hazard_contribution_points"), grid_id=gid, source_component="RISK_MODEL", unit="points"),
            fact("exposure_contribution_points", "Exposure contribution", grid.get("exposure_contribution_points"), grid_id=gid, source_component="RISK_MODEL", unit="points"),
            fact("vulnerability_contribution_points", "Vulnerability contribution", grid.get("vulnerability_contribution_points"), grid_id=gid, source_component="RISK_MODEL", unit="points"),
            fact("adaptive_deficit_contribution_points", "Adaptive deficit contribution", grid.get("adaptive_deficit_contribution_points"), grid_id=gid, source_component="RISK_MODEL", unit="points"),
        ]
        evidence.append(fact("risk_scale_max", "Risk scale maximum", 100, source_component="RISK_MODEL", unit="points", method="RISK_DISPLAY_SCALE_V1"))
        percentile = grid.get("risk_percentile_within_aoi")
        if isinstance(percentile, (int, float)):
            evidence.append(fact("risk_percentile_percent", "Risk percentile display", float(percentile) * 100, grid_id=gid, source_component="RISK_MODEL", unit="%", method="DISPLAY_PERCENTILE_V1"))
        # Append new categorical facts so the established numeric Evidence IDs
        # remain stable for existing clients and qualification fixtures.
        evidence.extend([
            fact("analysis_status", "Analysis status", grid.get("analysis_status"), grid_id=gid, source_component="RISK_MODEL"),
            fact("landsat_quality_flag", "Landsat quality flag", grid.get("landsat_quality_flag"), grid_id=gid, source_component="LANDSAT_9"),
            fact("sentinel_quality_flag", "Sentinel quality flag", grid.get("sentinel_quality_flag"), grid_id=gid, source_component="SENTINEL_2"),
        ])
        return ToolResult(tool_name="inspect_grid", data=data, evidence=evidence, result_count=1)

    def hotspots(self, limit: int = 10) -> ToolResult:
        rows = []
        evidence = []
        dominant_components: list[tuple[str, str]] = []
        for rank, hotspot in enumerate(self.repository.get_hotspots(limit), start=1):
            grid = self.repository.get_grid(hotspot["grid_id"])
            dominant = _dominant_weighted_contribution(grid)
            row = {
                "rank": rank, "grid_id": hotspot["grid_id"], "risk_score": hotspot["risk_score"],
                "risk_percentile_within_aoi": grid.get("risk_percentile_within_aoi"),
                "population_total": hotspot["population_total"], "primary_driver": grid.get("primary_driver"),
                "dominant_weighted_contribution": dominant,
            }
            rows.append(row)
            dominant_components.append((row["grid_id"], dominant))
            evidence.append(fact("hotspot_rank", f"Hotspot {rank} rank", rank, grid_id=row["grid_id"], source_component="RISK_MODEL", unit="rank"))
            evidence.append(fact("risk_score", f"Hotspot {rank} risk", row["risk_score"], grid_id=row["grid_id"], source_component="RISK_MODEL", unit="/100"))
            evidence.append(fact("population_total", f"Hotspot {rank} population", row["population_total"], grid_id=row["grid_id"], source_component="WORLDPOP", unit="people"))
            percentile = row.get("risk_percentile_within_aoi")
            if isinstance(percentile, (int, float)):
                evidence.append(fact("risk_percentile_percent", f"Hotspot {rank} percentile display", float(percentile) * 100, grid_id=row["grid_id"], source_component="RISK_MODEL", unit="%", method="DISPLAY_PERCENTILE_V1"))
        evidence.append(fact("risk_scale_max", "Risk scale maximum", 100, source_component="RISK_MODEL", unit="points", method="RISK_DISPLAY_SCALE_V1"))
        # Keep established hotspot and scale Evidence IDs stable by appending
        # the new decomposition facts after them.
        for grid_id, dominant in dominant_components:
            evidence.append(fact(
                "dominant_weighted_contribution",
                "Largest weighted contribution component",
                dominant,
                grid_id=grid_id,
                source_component="RISK_MODEL",
                method="DOMINANT_WEIGHTED_CONTRIBUTION_V1",
            ))
        return ToolResult(tool_name="list_hotspots", data=rows, evidence=evidence, result_count=len(rows))

    def compare(self, request: CompareGridsInput) -> ToolResult:
        grids = [self.repository.get_grid(gid) for gid in request.grid_ids]
        # NEXTGEN_P16: water-excluded grids have no risk score; comparing them
        # would fabricate numeric deltas. Fail with a controlled error, mirroring
        # the Cloudflare worker's compareTool.
        for grid in grids:
            if grid.get("analysis_status") != "ANALYZABLE_LAND" or grid.get("risk_score") is None:
                raise ValueError("COMPARE_UNAVAILABLE_NON_URBAN_WATER")
        rows = [self._grid_data(grid) for grid in grids]
        reference = grids[0]
        deltas = []
        for grid in grids[1:]:
            deltas.append({
                "from_grid_id": reference["grid_id"], "to_grid_id": grid["grid_id"],
                "risk_delta": _delta(grid.get("risk_score"), reference.get("risk_score")),
                "population_delta": _delta(grid.get("population_total"), reference.get("population_total")),
                "lst_delta": _delta(grid.get("lst_median_c"), reference.get("lst_median_c")),
                "green_delta": _delta(grid.get("green_fraction_land"), reference.get("green_fraction_land")),
                "hazard_delta": _delta(grid.get("hazard_score"), reference.get("hazard_score")),
                "exposure_score_delta": _delta(grid.get("exposure_score"), reference.get("exposure_score")),
            })
        evidence: list[EvidenceFact] = []
        for delta in deltas:
            evidence.extend([
                fact("risk_delta", "Risk difference", delta["risk_delta"], grid_id=delta["to_grid_id"], source_component="RISK_MODEL", method="COMPARE_DELTA_V1"),
                fact("population_delta", "Population difference", delta["population_delta"], grid_id=delta["to_grid_id"], source_component="WORLDPOP", method="COMPARE_DELTA_V1"),
                fact("lst_delta", "LST difference", delta["lst_delta"], grid_id=delta["to_grid_id"], source_component="LANDSAT_9", unit="°C", method="COMPARE_DELTA_V1"),
                fact("green_delta", "Green fraction difference", delta["green_delta"], grid_id=delta["to_grid_id"], source_component="SENTINEL_2", method="COMPARE_DELTA_V1"),
                fact("hazard_delta", "Hazard score difference", delta["hazard_delta"], grid_id=delta["to_grid_id"], source_component="RISK_MODEL", method="COMPARE_DELTA_V1"),
                fact("exposure_score_delta", "Exposure score difference", delta["exposure_score_delta"], grid_id=delta["to_grid_id"], source_component="RISK_MODEL", method="COMPARE_DELTA_V1"),
            ])
        for grid in grids:
            evidence.append(fact("risk_score", "Compared risk", grid.get("risk_score"), grid_id=grid["grid_id"], source_component="RISK_MODEL", unit="/100"))
            evidence.append(fact("population_total", "Compared population", grid.get("population_total"), grid_id=grid["grid_id"], source_component="WORLDPOP", unit="people"))
        evidence.append(fact("risk_scale_max", "Risk scale maximum", 100, source_component="RISK_MODEL", unit="points", method="RISK_DISPLAY_SCALE_V1"))
        for grid in grids:
            evidence.append(fact(
                "comparison_grid",
                "Pairwise comparison member",
                grid["grid_id"],
                grid_id=grid["grid_id"],
                source_component="RISK_MODEL",
                method="PAIRWISE_COMPARISON_MEMBERSHIP_V1",
            ))
        return ToolResult(tool_name="compare_grids", data={"grids": rows, "deltas": deltas}, evidence=evidence, result_count=len(rows))

    def query(self, request: QueryGridsInput) -> ToolResult:
        grids = [grid for grid in self.repository.iter_grids() if all(_matches(grid, condition) for condition in request.filters)]
        # Sort IDs first, then use a stable metric sort so ties remain grid_id ascending.
        grids.sort(key=lambda grid: grid["grid_id"])
        if request.sort_order == "desc":
            grids.sort(key=lambda grid: (grid.get(request.sort_by) is not None, _sort_value(grid.get(request.sort_by))), reverse=True)
        else:
            grids.sort(key=lambda grid: (grid.get(request.sort_by) is None, _sort_value(grid.get(request.sort_by))))
        total_matches = len(grids)
        rows = [self._grid_data(grid) for grid in grids[: request.limit]]
        evidence = [fact("query_result_count", "Query result count", len(rows), source_component="RISK_MODEL", unit="grids")]
        evidence.append(fact("query_total_match_count", "Query total matches", total_matches, source_component="RISK_MODEL", unit="grids"))
        for row in rows:
            evidence.append(fact("grid_result", "Query result", row["grid_id"], grid_id=row["grid_id"], source_component="RISK_MODEL"))
            for metric, component, row_unit in (("population_total", "WORLDPOP", "people"), ("lst_median_c", "LANDSAT_9", "°C"), ("exposure_score", "RISK_MODEL", None), ("green_fraction_land", "SENTINEL_2", None), ("risk_score", "RISK_MODEL", "/100")):
                if row.get(metric) is not None:
                    evidence.append(fact(metric, f"Query {metric}", row[metric], grid_id=row["grid_id"], source_component=component, unit=row_unit))
        evidence.append(fact("risk_scale_max", "Risk scale maximum", 100, source_component="RISK_MODEL", unit="points", method="RISK_DISPLAY_SCALE_V1"))
        for condition in request.filters:
            if condition.op not in {FilterOperator.GT, FilterOperator.GTE, FilterOperator.LT, FilterOperator.LTE}:
                evidence.append(fact("query_filter", f"{condition.field} filter", condition.value, source_component="RISK_MODEL", method="AGENT_QUERY_RELATIVE_SEMANTICS_V2"))
                continue
            method = "AGENT_QUERY_RELATIVE_SEMANTICS_V2"
            if condition.field in {"green_fraction_land", "lst_median_c", "risk_score"}:
                p75 = self.relative_threshold(condition.field, 0.75)
                p25 = self.relative_threshold(condition.field, 0.25)
                if abs(float(condition.value) - p75) <= 1e-12:
                    method = "DEMO_AOI_P75"
                elif abs(float(condition.value) - p25) <= 1e-12:
                    method = "DEMO_AOI_P25"
            component = "SENTINEL_2" if condition.field == "green_fraction_land" else "LANDSAT_9" if condition.field == "lst_median_c" else "WORLDPOP" if condition.field == "population_total" else "RISK_MODEL"
            threshold_unit = {"lst_median_c": "°C", "population_total": "people", "risk_score": "/100"}.get(condition.field)
            evidence.append(fact("query_threshold", f"{condition.field} threshold", condition.value, source_component=component, unit=threshold_unit, method=method))
        evidence.append(fact(
            "query_sort",
            "Query sort field",
            request.sort_by,
            source_component="RISK_MODEL",
            method=f"QUERY_SORT_{request.sort_order.upper()}",
        ))
        return ToolResult(tool_name="query_grids", data=rows, evidence=evidence, result_count=len(rows))

    def explain(self, grid_id: str) -> ToolResult:
        result = self.inspect(grid_id)
        grid = self.repository.get_grid(grid_id)
        contributions = [
            ("hazard", grid.get("hazard_contribution_points")),
            ("exposure", grid.get("exposure_contribution_points")),
            ("vulnerability", grid.get("vulnerability_contribution_points")),
            ("adaptive_capacity_deficit", grid.get("adaptive_deficit_contribution_points")),
        ]
        available = grid.get("risk_score") is not None
        ordered = sorted(contributions, key=lambda item: item[1] if item[1] is not None else float("-inf"), reverse=True) if available else []
        data = {**result.data, "primary_driver": grid.get("primary_driver") if available else None, "contribution_ranking": [{"component": key, "points": value} for key, value in ordered], "largest_contribution": ordered[0][0] if ordered else None, "second_largest_contribution": ordered[1][0] if len(ordered) > 1 else None, "risk_available": available}
        if ordered:
            result.evidence.append(fact(
                "dominant_weighted_contribution",
                "Largest weighted contribution",
                ordered[0][0],
                grid_id=grid["grid_id"],
                source_component="RISK_MODEL",
                method="DOMINANT_WEIGHTED_CONTRIBUTION_V1",
            ))
        result.tool_name = "explain_risk"
        result.data = data
        return result

    def methodology(self, topic: MethodologyTopic) -> ToolResult:
        summary = self.repository.get_summary()
        methods = summary["methods"]
        content = {
            "overview": "HeatSafe is a read-only relative heat-risk diagnostic for the selected 5 km x 5 km analysis area.",
            "risk_formula": "Risk = 0.40 H + 0.25 E + 0.20 V + 0.15 (1-A).",
            "risk_scope": "Scores are relative within the selected analysis area, not mortality, health-outcome, or citywide absolute probabilities.",
            "hazard": "Hazard combines 0.7 within-AOI spatial LST percentile with 0.3 shared ERA5-Land temporal severity.",
            "exposure": "Exposure is the normalized log1p population proxy for each analysis grid.",
            "vulnerability": "Vulnerability = 0.7 elderly share (65+) + 0.3 child share (0-14).",
            "adaptive_capacity": "Adaptive capacity is a vegetation-based proxy from green fraction among valid land pixels; the risk term is 1-A.",
            "worldpop": "WorldPop 2026 official R2025A 100 m products are transferred to 250 m grids by fractional-area count transfer.",
            "landsat": "Landsat 9 surface temperature observations use a 100 m thermal source aggregated to 250 m grids.",
            "sentinel2": "Sentinel-2 10 m optical observations provide NDVI, green fraction, and water classification aggregated to 250 m grids.",
            "era5": "ERA5-Land supplies shared temporal heat context for the analysis area; no artificial 250 m spatial variation is created.",
            "water_rule": "Cells with water fraction >= 0.50 are NON_URBAN_WATER and have no risk score.",
            "qa": summary["qa_contract_version"],
            "limitations": "The model is PRELIMINARY_HEURISTIC and supports diagnostic prioritization, not causal policy optimization or scenario simulation.",
        }[topic.value]
        evidence = [fact("methodology", topic.value, content, source_component="RISK_MODEL", source_ref="m4c1_qa_contract")]
        if topic == MethodologyTopic.WATER_RULE:
            evidence.append(fact(
                "water_exclusion_policy",
                "Water exclusion policy",
                "NON_URBAN_WATER grids are excluded from risk scoring",
                source_component="RISK_MODEL",
                source_ref="m4c1_qa_contract",
                method="WATER_EXCLUSION_POLICY_V1",
            ))
        return ToolResult(tool_name="get_methodology", data={"topic": topic.value, "text": content, "methods": methods, "risk_scope": summary["risk_scope"]}, evidence=evidence, result_count=1)


    def data_times(self) -> ToolResult:
        """NEXTGEN_P21_A: temporal inventory driven by the versioned artifact
        temporal_inventory_v1.json, generated from real provenance metadata by
        scripts/phase21/build_temporal_inventory.py. No hardcoded dates: a
        missing time field surfaces as quality_flag=TEMPORAL_METADATA_INCOMPLETE
        (TEMPORAL_INVENTORY_V2). Mirrors the Cloudflare worker."""
        # NEXTGEN_P21_A1: consume the derived inventory from the Next-Gen tree
        # (same file the Worker bundles); fall back to artifact-adjacent for
        # alternative deployments. Missing → controlled degraded response.
        derived_inventory = Path(__file__).resolve().parents[3] / "data_derived" / "temporal_inventory_v1.json"
        adjacent_inventory = self.repository.artifact_path.parent / "temporal_inventory_v1.json"
        inventory_path = derived_inventory if derived_inventory.exists() else adjacent_inventory
        if not inventory_path.exists():
            return ToolResult(
                tool_name="get_data_times",
                data={"data_mode": "REAL", "quality_flag": "TEMPORAL_METADATA_INCOMPLETE", "records": [], "missing_source": str(inventory_path.name)},
                evidence=[fact("temporal_quality_flag", "Temporal metadata quality flag", "TEMPORAL_METADATA_INCOMPLETE", source_component="DATA_TIMES", method="TEMPORAL_INVENTORY_V2")],
                result_count=0,
            )
        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        sat = (inventory.get("satellite_events") or [{}])[0]
        rea = inventory.get("reanalysis_coverage", {})
        actual = rea.get("actual_coverage") or {}
        pop = inventory.get("population_reference", {})
        baseline = inventory.get("baseline_period", {})
        if not sat.get("observation_time_utc") or not rea.get("requested_coverage_start"):
            return ToolResult(
                tool_name="get_data_times",
                data={"data_mode": "REAL", "quality_flag": "TEMPORAL_METADATA_INCOMPLETE", "records": []},
                evidence=[fact("temporal_quality_flag", "Temporal metadata quality flag", "TEMPORAL_METADATA_INCOMPLETE", source_component="DATA_TIMES", method="TEMPORAL_INVENTORY_V2")],
                result_count=0,
            )
        records = [
            {"record_id": f"landsat_lst_{sat.get('observation_date')}", "source_product": sat.get("source_product"), "platform": sat.get("platform"), "scene_id": sat.get("scene_id"), "variable": "land_surface_temperature", "unit": "°C", "observation_time": sat.get("observation_time_utc"), "time_precision": sat.get("observation_time_precision"), "valid_time": sat.get("observation_date"), "spatial_resolution": "100 m thermal source aggregated to 250 m grids", "temporal_resolution": "single overpass", "data_mode": sat.get("data_mode"), "quality": "QA-screened in the M2 pipeline"},
            {"record_id": f"era5_event_{rea.get('requested_coverage_start')}_{rea.get('requested_coverage_end')}", "source_product": rea.get("source_product"), "variable": "air_temperature_2m", "unit": "°C", "requested_coverage_start": rea.get("requested_coverage_start"), "requested_coverage_end": rea.get("requested_coverage_end"), "requested_coverage_hours": rea.get("requested_coverage_hours"), "actual_coverage_status": actual.get("status", "UNKNOWN"), "actual_earliest_time_utc": actual.get("earliest_time_utc"), "actual_latest_time_utc": actual.get("latest_time_utc"), "actual_unique_timestamp_count": actual.get("unique_timestamp_count"), "requested_vs_actual": actual.get("requested_vs_actual", "UNKNOWN"), "time_precision": "hourly_window", "valid_time": f"{rea.get('requested_coverage_start')}/{rea.get('requested_coverage_end')}", "spatial_resolution": rea.get("spatial_resolution_note"), "temporal_resolution": rea.get("time_resolution"), "data_mode": rea.get("data_mode"), "quality": "single grid point near the AOI centroid; release delay applies"},
            {"record_id": "worldpop_reference", "source_product": pop.get("dataset"), "variable": "population_count", "unit": "people", "reference_year": pop.get("reference_year"), "time_precision": "model_reference_year", "valid_time": str(pop.get("reference_year")), "spatial_resolution": f"{pop.get('resolution')} gridded model", "data_mode": pop.get("data_mode"), "quality": pop.get("note")},
            {"record_id": "era5_baseline_climatology", "source_product": baseline.get("source_product"), "variable": "air_temperature_2m_climatology", "unit": "°C", "reference_period": baseline.get("reference_period"), "time_precision": "climatological_period", "valid_time": baseline.get("reference_period"), "spatial_resolution": "~9 km reanalysis grid point", "temporal_resolution": "climatological mean", "data_mode": baseline.get("data_mode"), "quality": "30-year climatology baseline"},
        ]
        evidence = [
            fact("satellite_event_count", "Independent satellite thermal events in the analysis", inventory.get("satellite_event_count"), source_component="DATA_TIMES", unit="events", method="TEMPORAL_INVENTORY_V2"),
            fact("comparable_lst_timepoint_count", "Comparable LST timepoints", inventory.get("comparable_lst_timepoint_count"), source_component="DATA_TIMES", unit="timepoints", method="TEMPORAL_INVENTORY_V2"),
            fact("multi_temporal_comparison_available", "Multi-temporal comparison available", inventory.get("multi_temporal_comparison_available"), source_component="DATA_TIMES", method="TEMPORAL_INVENTORY_V2"),
            fact("era5_requested_coverage_hours", "ERA5 requested window coverage", rea.get("requested_coverage_hours"), source_component="DATA_TIMES", unit="hours", method="TEMPORAL_INVENTORY_V2"),
            fact("era5_actual_coverage_class", "ERA5 actual coverage vs requested", actual.get("requested_vs_actual", "UNKNOWN"), source_component="DATA_TIMES", method="TEMPORAL_INVENTORY_V2"),
            fact("era5_actual_unique_timestamps", "ERA5 actual unique hourly timestamps", actual.get("unique_timestamp_count"), source_component="DATA_TIMES", unit="timestamps", method="TEMPORAL_INVENTORY_V2"),
            fact("population_reference_year", "Population model reference year", pop.get("reference_year"), source_component="DATA_TIMES", unit="year", method="TEMPORAL_INVENTORY_V2"),
            fact("time_precision_statement", "Time precision statement", inventory.get("time_precision_statement"), source_component="DATA_TIMES", method="TEMPORAL_INVENTORY_V2"),
        ]
        for record in records:
            evidence.append(fact("data_time_record", f"Temporal record {record['record_id']}", record["record_id"], source_component="DATA_TIMES", source_ref=record.get("scene_id") or record.get("source_product"), method="TEMPORAL_INVENTORY_V2"))
        return ToolResult(
            tool_name="get_data_times",
            data={"data_mode": "REAL", "quality_flag": "OK", "inventory_version": inventory.get("inventory_version"), "artifact_sha256": inventory.get("artifact_sha256"), "time_display": f"Landsat-9 overpass {sat.get('observation_time_utc')} (UTC); ERA5 requested window {rea.get('requested_coverage_start')}/{rea.get('requested_coverage_end')} (actual: {actual.get('requested_vs_actual', 'UNKNOWN')}, {actual.get('unique_timestamp_count', '?')} hourly timestamps); population reference year {pop.get('reference_year')}", "records": records, "comparison_available": inventory.get("multi_temporal_comparison_available")},
            evidence=evidence,
            result_count=len(records),
        )

def _delta(value: Any, reference: Any) -> float | None:
    if value is None or reference is None:
        return None
    return float(value) - float(reference)


def _dominant_weighted_contribution(grid: dict[str, Any]) -> str:
    contributions = {
        "hazard": grid.get("hazard_contribution_points"),
        "exposure": grid.get("exposure_contribution_points"),
        "vulnerability": grid.get("vulnerability_contribution_points"),
        "adaptive_capacity_deficit": grid.get("adaptive_deficit_contribution_points"),
    }
    available = {key: float(value) for key, value in contributions.items() if isinstance(value, (int, float))}
    if not available:
        raise ValueError(f"hotspot has no weighted contribution values: {grid.get('grid_id')}")
    return max(available, key=available.get)


def _sort_value(value: Any) -> Any:
    return value if value is not None else float("-inf")


def _matches(grid: dict[str, Any], condition: GridFilter) -> bool:
    actual = grid.get(condition.field)
    expected = condition.value
    if condition.op.value == "in":
        if not isinstance(expected, list):
            return False
        return actual in expected
    if actual is None:
        return False
    if condition.op.value == "eq": return actual == expected
    if condition.op.value == "gt": return actual > expected
    if condition.op.value == "gte": return actual >= expected
    if condition.op.value == "lt": return actual < expected
    if condition.op.value == "lte": return actual <= expected
    return False