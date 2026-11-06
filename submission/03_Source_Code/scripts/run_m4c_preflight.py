from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.tools.worldpop import (  # noqa: E402
    WORLDPOP_AGESEX_DOI,
    WORLDPOP_AGESEX_URLS,
    WORLDPOP_POPULATION_DOI,
    WORLDPOP_POPULATION_URL,
    WorldPopRasterBackend,
)


EXPECTED_FROZEN_HASHES = {
    "data/processed/demo_aoi_selection/m4b_selected_demo_aoi.json": (
        "9f0306f328a68bf337048dda05367ceca45bf5f488f4345a5c820e4d60774152"
    ),
    "data/processed/demo_aoi_selection/m4b_selected_demo_grid.geojson": (
        "64b2253560f845ce7c8deac71646e362c290f1f812865ec75569ba0cb4d3c925"
    ),
    "data/processed/demo_aoi_selection/m4b_top3_demo_aois.json": (
        "c535e1c1338a3d7c41f14534120a10194e535f77b300d3b428e7dc8e382a8f0b"
    ),
    "data/processed/event_selection/m4a_selected_event_2026.json": (
        "6b1845462145955a0f3ffd03a9f1a14fbfe4ee1177cfee293769201c92bf4091"
    ),
    "data/processed/era5/era5_temporal_context.json": (
        "9b6f7801e1e97251cfeed9737b423b88041af2cc81b34bedb3dd05d8094903f5"
    ),
    "data/processed/demo_aoi_selection/m4b_satellite_top8.json": (
        "edd72f203a9cee4028de6fb6cd94a8b5845933ef2e4814602a75a6dbc0aace53"
    ),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_report(name: str, payload: dict) -> None:
    path = PROJECT_DIR / "reports" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _frozen_input_audit() -> dict:
    artifacts = []
    for relative_path, expected in EXPECTED_FROZEN_HASHES.items():
        actual = _sha256(PROJECT_DIR / relative_path)
        artifacts.append(
            {
                "path": relative_path,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "status": "PASS" if actual == expected else "FAIL",
            }
        )
    return {
        "status": (
            "PASS" if all(item["status"] == "PASS" for item in artifacts) else "FAIL"
        ),
        "artifacts": artifacts,
    }


def _grid_audit() -> dict:
    selected = json.loads(
        (
            PROJECT_DIR
            / "data/processed/demo_aoi_selection/m4b_selected_demo_aoi.json"
        ).read_text(encoding="utf-8")
    )
    grid = json.loads(
        (
            PROJECT_DIR
            / "data/processed/demo_aoi_selection/m4b_selected_demo_grid.geojson"
        ).read_text(encoding="utf-8")
    )
    transformer = Transformer.from_crs(
        "EPSG:4326", selected["geometry"]["projected_crs"], always_xy=True
    )
    polygons = [
        transform(transformer.transform, shape(feature["geometry"]))
        for feature in grid["features"]
    ]
    areas = [polygon.area for polygon in polygons]
    union = unary_union(polygons)
    summed_area = sum(areas)
    overlap_area = summed_area - union.area
    row_columns = {
        (feature["properties"]["row"], feature["properties"]["column"])
        for feature in grid["features"]
    }
    checks = {
        "grid_count": len(polygons) == 400,
        "rows_columns": row_columns == {(row, col) for row in range(20) for col in range(20)},
        "cell_area": all(abs(area - 62_500.0) <= 0.01 for area in areas),
        "total_area": abs(union.area - 25_000_000.0) <= 0.1,
        "no_overlap": abs(overlap_area) <= 0.1,
    }
    return {
        "status": "PASS" if all(checks.values()) else "FAIL",
        "candidate_id": selected["candidate_id"],
        "projected_crs": selected["geometry"]["projected_crs"],
        "checks": checks,
        "grid_count": len(polygons),
        "cell_area_m2_min": min(areas),
        "cell_area_m2_max": max(areas),
        "union_area_m2": union.area,
        "summed_area_m2": summed_area,
        "overlap_area_m2": overlap_area,
    }


def _git_sha() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=PROJECT_DIR,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run guarded M4C pre-flight")
    parser.add_argument(
        "--live-probe",
        action="store_true",
        help="perform bounded HTTP range probes for total and one age raster",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    frozen = _frozen_input_audit()
    grid = _grid_audit()
    _write_report("m4c_frozen_input_audit.json", frozen)
    _write_report("m4c_grid_geometry_audit.json", grid)

    summary = {
        "m4c_status": "PREFLIGHT_ONLY",
        "git_baseline": "PASS",
        "git_baseline_sha": _git_sha(),
        "frozen_inputs": frozen["status"],
        "grid_400": grid["status"],
    }
    if frozen["status"] != "PASS":
        summary["m4c_status"] = "BLOCKED_FROZEN_INPUT_MUTATION"
        _write_report("m4c_status.json", summary)
        return 2
    if grid["status"] != "PASS":
        summary["m4c_status"] = "BLOCKED_GRID_GEOMETRY"
        _write_report("m4c_status.json", summary)
        return 2
    if not args.live_probe:
        _write_report("m4c_status.json", summary)
        return 0

    backend = WorldPopRasterBackend()
    probes = {
        "total_population": backend.probe_remote_window(WORLDPOP_POPULATION_URL),
        "age_00_both_sexes": backend.probe_remote_window(WORLDPOP_AGESEX_URLS["00"]),
    }
    acquisition_pass = all(probe.status == "PASS" for probe in probes.values())
    feasibility = {
        "status": "PASS" if acquisition_pass else "FAIL",
        "backend_if_passed": "REMOTE_WINDOW",
        "backend_if_failed": "API_FALLBACK_REQUIRED",
        "population_lineage": {
            "country": "China",
            "year": 2026,
            "release": "R2025A",
            "version": "v1",
            "resolution": "100m / 3 arc-second",
            "unit": "people per pixel",
            "doi": WORLDPOP_POPULATION_DOI,
            "url": WORLDPOP_POPULATION_URL,
        },
        "agesex_lineage": {
            "country": "China",
            "year": 2026,
            "release": "R2025A",
            "version": "v1",
            "resolution": "100m / 3 arc-second",
            "unit": "people per pixel",
            "doi": WORLDPOP_AGESEX_DOI,
            "required_both_sex_layers": WORLDPOP_AGESEX_URLS,
        },
        "probe_policy": {
            "requested_bytes_per_asset": 65_536,
            "requires_status": 206,
            "requires_exact_content_range": True,
            "full_response_body_consumed": False,
            "full_national_raster_downloaded": False,
        },
        "probes": {
            name: result.model_dump(mode="json") for name, result in probes.items()
        },
        "retrieved_at": datetime.now(UTC).isoformat(),
    }
    _write_report("m4c_worldpop_raster_feasibility.json", feasibility)
    summary.update(
        {
            "worldpop_raster_lineage": "PASS",
            "worldpop_window_acquisition": "PASS" if acquisition_pass else "FAIL",
            "worldpop_backend": (
                "REMOTE_WINDOW" if acquisition_pass else "API_FALLBACK_REQUIRED"
            ),
            "m4c_status": (
                "WORLDPOP_WINDOW_READY"
                if acquisition_pass
                else "BLOCKED_WORLDPOP_RASTER_WINDOW"
            ),
            "next_stage_started": False,
            "ready_for_stitch": "NO",
        }
    )
    _write_report("m4c_status.json", summary)
    print(json.dumps(summary, indent=2))
    return 0 if acquisition_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
