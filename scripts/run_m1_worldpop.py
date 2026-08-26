from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from shapely.geometry import mapping, shape  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

from app.config import settings  # noqa: E402
from app.grid import build_pilot_grid, write_pilot_geojson  # noqa: E402
from app.tools.worldpop import (  # noqa: E402
    PopulationConservationAudit,
    RequestBudget,
    WorldPopAPIBackend,
    WorldPopArtifact,
    WorldPopCache,
    WorldPopClient,
)
from app.tools.worldpop.client import WorldPopClientError  # noqa: E402
from app.tools.worldpop.processing import write_artifact, write_audit  # noqa: E402
from app.tools.worldpop.provenance import (  # noqa: E402
    WorldPopApiProvenance,
    file_checksum,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run bounded WorldPop M1 stages")
    parser.add_argument("--stage", type=int, choices=[1, 5, 100], required=True)
    parser.add_argument(
        "--request-budget",
        type=int,
        default=settings.worldpop_request_budget,
        help="Persistent daily HTTP request ceiling, including polls",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    grid = build_pilot_grid()
    processed_dir = PROJECT_DIR / "data/processed/worldpop"
    provenance_dir = PROJECT_DIR / "data/provenance/worldpop"
    cache = WorldPopCache(PROJECT_DIR / "data/raw/worldpop/api")
    write_pilot_geojson(grid, processed_dir / "pilot_grids.geojson")
    budget = RequestBudget(cache.manifests / "daily_budget.json", args.request_budget)
    client = WorldPopClient(
        base_url=settings.worldpop_api_url,
        api_key=settings.worldpop_api_key,
        cache=cache,
        budget=budget,
        poll_initial_seconds=settings.worldpop_poll_initial_seconds,
        poll_max_seconds=settings.worldpop_poll_max_seconds,
        task_timeout_seconds=settings.worldpop_task_timeout_seconds,
    )
    backend = WorldPopAPIBackend(client=client, provenance_dir=provenance_dir)
    checkpoint_path = cache.manifests / "m1_checkpoint.json"
    checkpoint = cache.read_json(checkpoint_path) or {
        "completed_grid_ids": [],
        "failed": {},
    }
    results = []
    failed = 0
    blocker = None
    for cell in grid.cells[: args.stage]:
        try:
            results.append(backend.fetch_grid(cell))
            if cell.grid_id not in checkpoint["completed_grid_ids"]:
                checkpoint["completed_grid_ids"].append(cell.grid_id)
            checkpoint["failed"].pop(cell.grid_id, None)
            checkpoint["last_grid_id"] = cell.grid_id
            cache.write_json(checkpoint_path, checkpoint)
        except (WorldPopClientError, ValueError) as error:
            failed += 1
            blocker = f"{type(error).__name__}: {error}"
            checkpoint["failed"][cell.grid_id] = blocker
            checkpoint["stopped_at_grid_id"] = cell.grid_id
            checkpoint["resume_command"] = (
                f".venv/bin/python scripts/run_m1_worldpop.py --stage {args.stage}"
            )
            cache.write_json(checkpoint_path, checkpoint)
            break

    whole_population = None
    whole_result = None
    whole_source = results[0].data_source if results else "N/A"
    if blocker is None and args.stage == 100 and len(results) == 100:
        whole_geometry = mapping(
            unary_union([shape(cell.geometry_wgs84) for cell in grid.cells])
        )
        try:
            whole_population, whole_result, whole_source = backend.fetch_whole_population(
                whole_geometry
            )
            whole_provenance = WorldPopApiProvenance(
                dataset=whole_source,
                api_url=client.base_url,
                endpoint="/population",
                year=2026,
                resolution="100m",
                data_source=whole_source,
                grid_id="HZP-WHOLE-AREA",
                geometry_wgs84=whole_geometry,
                task_id=whole_result.task_id,
                request_hash=whole_result.request_hash,
                submitted_at=whole_result.submitted_at,
                retrieved_at=whole_result.retrieved_at,
                raw_response_path=str(whole_result.response_path),
                checksum=file_checksum(whole_result.response_path),
            )
            (provenance_dir / "HZP-WHOLE-AREA.json").write_text(
                whole_provenance.model_dump_json(indent=2) + "\n", encoding="utf-8"
            )
        except (WorldPopClientError, ValueError) as error:
            failed += 1
            blocker = f"whole-area audit failed: {type(error).__name__}: {error}"
            checkpoint["whole_area_error"] = blocker
            cache.write_json(checkpoint_path, checkpoint)

    artifact = WorldPopArtifact(
        api_url=client.base_url,
        projected_crs=grid.projected_crs,
        pilot_bbox_wgs84=grid.bbox_wgs84,
        grids=results,
    )
    suffix = "" if args.stage == 100 and len(results) == 100 else f".stage{args.stage}"
    json_path = processed_dir / f"worldpop_population_2026{suffix}.json"
    parquet_path = processed_dir / f"worldpop_population_2026{suffix}.parquet"
    if results:
        write_artifact(artifact, json_path, parquet_path)

    grid_sum = sum(item.population_total for item in results)
    absolute = (
        abs(grid_sum - whole_population) if whole_population is not None else None
    )
    relative = (
        absolute / max(whole_population, 1e-12)
        if absolute is not None and whole_population is not None
        else None
    )
    audit = PopulationConservationAudit(
        pilot_bbox=grid.bbox_wgs84,
        projected_crs=grid.projected_crs,
        grid_count=len(results),
        total_population_sum=grid_sum,
        population_age_0_14_sum=sum(item.population_age_0_14 for item in results),
        population_age_65_plus_sum=sum(
            item.population_age_65_plus for item in results
        ),
        whole_area_population=whole_population,
        population_conservation_absolute_difference=absolute,
        population_conservation_relative_difference=relative,
        population_conservation_status=(
            "OBSERVED_DIFFERENCE" if relative is not None and relative > 0 else "NOT_RUN"
        ),
        population_conservation_note=(
            "Grid totals are retained without scaling. Differences may arise from "
            "the API's raster-pixel inclusion and polygon-boundary behavior because "
            "the 250 m projected grid is not aligned to the underlying 100 m raster."
            if relative is not None
            else "Whole-area audit is only run after all 100 grids complete."
        ),
        successful_tasks=len(results) + (1 if whole_result else 0),
        failed_tasks=failed,
        cached_tasks=client.cache_hits,
        http_request_count=budget.count,
        http_request_count_this_run=client.http_request_count,
        data_source=whole_source,
        year=2026,
        resolution="100m",
        license="CC BY 4.0",
    )
    report_path = PROJECT_DIR / (
        "reports/m1_worldpop_audit.json"
        if args.stage == 100
        else f"reports/m1_worldpop_audit.stage{args.stage}.json"
    )
    write_audit(audit, report_path)

    if args.stage == 1 and results:
        sample_dir = PROJECT_DIR / "docs/worldpop/sample_responses"
        sample_dir.mkdir(parents=True, exist_ok=True)
        first = results[0]
        shutil.copyfile(
            first.raw_response_path, sample_dir / "agesex_completed_task.json"
        )
        request_path = cache.request_path(first.request_hash)
        shutil.copyfile(request_path, sample_dir / "agesex_request.json")

    status = "PASS" if blocker is None and len(results) == args.stage else "PARTIAL"
    print(
        json.dumps(
            {
                "stage": args.stage,
                "status": status,
                "completed_grids": len(results),
                "remaining_grids": 100 - len(checkpoint["completed_grid_ids"]),
                "http_request_count_this_run": client.http_request_count,
                "daily_request_count": budget.count,
                "cache_hits": client.cache_hits,
                "failed_tasks": failed,
                "checkpoint": str(checkpoint_path),
                "artifact": str(json_path) if results else None,
                "audit": str(report_path),
                "blocker": blocker,
            },
            indent=2,
        )
    )
    return 0 if status == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
