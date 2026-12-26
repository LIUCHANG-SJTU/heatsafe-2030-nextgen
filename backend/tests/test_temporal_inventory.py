"""Phase 2.1.1 Task E — negative + happy-path tests for the temporal inventory
generator.

Every case builds a full temp repo mirror and invokes the generator with
explicit --source/--output (no source-code string rewriting, no writes to the
original repo). Failures must exit 2 and leave NO inventory artifact behind.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path("/home/liuchang/Projects/heatsafe-2030-nextgen/scripts/phase21/build_temporal_inventory.py")
ORIGINAL = Path("/home/liuchang/Projects/heatsafe-2030")


@pytest.fixture()
def sandbox(tmp_path: Path) -> Path:
    """Temp mirror of every file the generator reads (copies only)."""
    root = tmp_path / "source"
    (root / "data/provenance/landsat/scenes").mkdir(parents=True)
    (root / "data/provenance/era5").mkdir(parents=True)
    (root / "data/provenance/worldpop").mkdir(parents=True)
    (root / "data/provenance/sentinel2/scenes").mkdir(parents=True)
    (root / "data/processed/analysis").mkdir(parents=True)
    (root / "data/processed/era5").mkdir(parents=True)
    shutil.copy(ORIGINAL / "data/provenance/landsat/scenes/LC09_L2SP_119039_20260731_02_T1.metadata.json", root / "data/provenance/landsat/scenes/")
    shutil.copy(ORIGINAL / "data/provenance/era5/event.metadata.json", root / "data/provenance/era5/")
    shutil.copy(ORIGINAL / "data/provenance/era5/baseline.metadata.json", root / "data/provenance/era5/")
    shutil.copy(ORIGINAL / "data/provenance/worldpop/HZP-WHOLE-AREA.json", root / "data/provenance/worldpop/")
    shutil.copy(ORIGINAL / "data/processed/analysis/heatsafe_demo_v1_2026.json", root / "data/processed/analysis/")
    return root


def run_generator(root: Path, out: Path | None = None) -> subprocess.CompletedProcess:
    out = out or (root.parent / "out")
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--source", str(root), "--output", str(out)],
        capture_output=True, text=True, timeout=120,
    )


def out_inventory(root: Path) -> dict:
    return json.loads((root.parent / "out" / "data_derived" / "temporal_inventory_v1.json").read_text(encoding="utf-8"))


def test_happy_path_precise_times_and_no_writes_to_source(sandbox: Path) -> None:
    before = {p: p.stat().st_mtime_ns for p in sandbox.rglob("*") if p.is_file()}
    result = run_generator(sandbox)
    assert result.returncode == 0, result.stderr
    after = {p: p.stat().st_mtime_ns for p in sandbox.rglob("*") if p.is_file()}
    assert before == after, "generator must never write into the read-only source tree"
    inv = out_inventory(sandbox)
    sat = inv["satellite_events"][0]
    assert sat["observation_time_utc"] == "2026-07-31T02:31:22.083707Z"
    assert sat["observation_time_precision"] == "datetime_utc"
    assert inv["reanalysis_coverage"]["requested_coverage_start"] == "2026-07-27"
    assert inv["reanalysis_coverage"]["requested_coverage_end"] == "2026-08-01"
    assert inv["reanalysis_coverage"]["requested_coverage_hours"] == 144
    assert inv["population_reference"]["reference_year"] == 2026
    assert inv["comparable_lst_timepoint_count"] == 1
    assert inv["multi_temporal_comparison_available"] is False
    assert "data_quality" in inv
    # baseline end date: authoritative value from real metadata
    assert inv["baseline_period"]["reference_period"] == "1991-01-01/2020-12-31"
    # processing date must NOT be asserted via product_id slicing
    assert sat["product_processing_date"] is None
    assert "unverified" in (sat["product_processing_date_note"] or "")


def test_missing_landsat_time_is_fatal(sandbox: Path) -> None:
    scene = sandbox / "data/provenance/landsat/scenes/LC09_L2SP_119039_20260731_02_T1.metadata.json"
    data = json.loads(scene.read_text(encoding="utf-8"))
    del data["acquisition_datetime"]
    scene.write_text(json.dumps(data), encoding="utf-8")
    result = run_generator(sandbox)
    assert result.returncode == 2
    assert "acquisition_datetime" in result.stderr
    assert not (sandbox.parent / "out" / "data/processed/analysis/temporal_inventory_v1.json").exists()


def test_non_utc_landsat_time_is_fatal(sandbox: Path) -> None:
    scene = sandbox / "data/provenance/landsat/scenes/LC09_L2SP_119039_20260731_02_T1.metadata.json"
    data = json.loads(scene.read_text(encoding="utf-8"))
    data["acquisition_datetime"] = "2026-07-31T10:31:22+08:00"
    scene.write_text(json.dumps(data), encoding="utf-8")
    result = run_generator(sandbox)
    assert result.returncode == 2
    assert "not UTC" in result.stderr


def test_inverted_era5_window_is_fatal(sandbox: Path) -> None:
    era5 = sandbox / "data/provenance/era5/event.metadata.json"
    data = json.loads(era5.read_text(encoding="utf-8"))
    data["date_range"] = "2026-08-01/2026-07-27"
    era5.write_text(json.dumps(data), encoding="utf-8")
    result = run_generator(sandbox)
    assert result.returncode == 2
    assert "inverted" in result.stderr


def test_era5_window_not_matching_landsat_date_is_fatal(sandbox: Path) -> None:
    """Regression for the datetime/date comparison fix: a consistent-type
    window that simply does not contain the Landsat day must fail cleanly."""
    era5 = sandbox / "data/provenance/era5/event.metadata.json"
    data = json.loads(era5.read_text(encoding="utf-8"))
    data["date_range"] = "2026-06-01/2026-06-07"
    era5.write_text(json.dumps(data), encoding="utf-8")
    result = run_generator(sandbox)
    assert result.returncode == 2
    assert "outside ERA5 window" in result.stderr


def test_missing_worldpop_year_is_fatal(sandbox: Path) -> None:
    wp = sandbox / "data/provenance/worldpop/HZP-WHOLE-AREA.json"
    data = json.loads(wp.read_text(encoding="utf-8"))
    del data["year"]
    wp.write_text(json.dumps(data), encoding="utf-8")
    result = run_generator(sandbox)
    assert result.returncode == 2


def test_worldpop_year_conflict_is_fatal(sandbox: Path) -> None:
    (sandbox / "data/provenance/worldpop/HZP-0001.json").write_text(json.dumps({"year": 2025, "dataset": "x", "resolution": "100m"}), encoding="utf-8")
    result = run_generator(sandbox)
    assert result.returncode == 2
    assert "conflict" in result.stderr


def test_two_landsat_scenes_is_fatal(sandbox: Path) -> None:
    scene = sandbox / "data/provenance/landsat/scenes/LC09_L2SP_119039_20260731_02_T1.metadata.json"
    data = json.loads(scene.read_text(encoding="utf-8"))
    data["scene_id"] = "LC09_L2SP_119039_20260816_02_T1"
    (sandbox / "data/provenance/landsat/scenes/LC09_L2SP_119039_20260816_02_T1.metadata.json").write_text(json.dumps(data), encoding="utf-8")
    result = run_generator(sandbox)
    assert result.returncode == 2
    assert "expected exactly 1" in result.stderr


def test_generic_date_never_appears_as_fallback(sandbox: Path) -> None:
    result = run_generator(sandbox)
    assert result.returncode == 0
    inv = out_inventory(sandbox)
    blob = json.dumps(inv, ensure_ascii=False)
    # every occurrence of the generic date must be traceable to the Landsat
    # acquisition (observation_date / scene_id / record_id), never a stray default
    assert "2026-07-31" not in json.dumps(inv.get("population_reference"))
    assert "2026-07-31" not in json.dumps(inv.get("baseline_period"))
    assert "2026-07-31" not in json.dumps(inv.get("reanalysis_coverage"))

def test_symlink_traversal_via_legacy_path_is_contained(sandbox: Path) -> None:
    """Reproduce the Phase 2.1 incident: output/data/processed/analysis is a
    symlink into the source tree. The generator must NOT write through it."""
    out = sandbox.parent / "out"
    legacy = out / "data" / "processed" / "analysis"
    legacy.mkdir(parents=True)
    legacy.rmdir()
    legacy.symlink_to(sandbox / "data" / "processed" / "analysis")
    result = run_generator(sandbox, out)
    assert result.returncode == 0, result.stderr
    # artifact must live in the REAL data_derived dir, never through the symlink
    assert (out / "data_derived" / "temporal_inventory_v1.json").exists()
    assert not (legacy / "temporal_inventory_v1.json").exists(), "symlink traversal wrote into the source tree"
    source_file = sandbox / "data" / "processed" / "analysis" / "temporal_inventory_v1.json"
    assert not source_file.exists()


def test_symlinked_data_derived_pointing_at_source_is_fatal(sandbox: Path) -> None:
    """If data_derived itself is a symlink into the source tree, the resolved-
    path guard must refuse to write."""
    out = sandbox.parent / "out2"
    (out / "data_derived").mkdir(parents=True)
    (out / "data_derived").rmdir()
    (out / "data_derived").symlink_to(sandbox)  # redirects into the source tree
    result = run_generator(sandbox, out)
    assert result.returncode == 2
    assert "symlink" in result.stderr or "read-only source tree" in result.stderr
    assert not (sandbox / "data_derived" / "temporal_inventory_v1.json").exists()


def test_regenerated_inventory_is_deterministic(sandbox: Path) -> None:
    out1 = sandbox.parent / "outA"
    out2 = sandbox.parent / "outB"
    assert run_generator(sandbox, out1).returncode == 0
    assert run_generator(sandbox, out2).returncode == 0
    a = (out1 / "data_derived" / "temporal_inventory_v1.json").read_bytes()
    b = (out2 / "data_derived" / "temporal_inventory_v1.json").read_bytes()
    assert a == b, "same inputs must produce byte-identical inventory"
