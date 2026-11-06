from __future__ import annotations

import json
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[2]
ARTIFACT = PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json"
DIAGNOSTIC = PROJECT / "reports/m4c1_grid_qa_diagnostics.json"


def _rows():
    return json.loads(DIAGNOSTIC.read_text(encoding="utf-8"))


def test_m4c1_reproduces_old_53_grid_baseline() -> None:
    rows = _rows()
    assert sum(row["current_analyzable"] for row in rows) == 53
    assert sum(row["current_analysis_status"] == "NON_URBAN_WATER" for row in rows) == 85


def test_m4c1_landsat_fraction_uses_canonical_denominator() -> None:
    land = [row for row in _rows() if row["water_fraction_grid"] < 0.50]
    artifact = {row["grid_id"]: row for row in json.loads(ARTIFACT.read_text(encoding="utf-8"))["grids"]}
    assert all(abs(artifact[row["grid_id"]]["lst_valid_fraction"] - row["landsat_valid_fraction_inside"]) < 1e-12 for row in land)


def test_m4c1_landsat_quality_reuses_m2_contract() -> None:
    land = [row for row in _rows() if row["water_fraction_grid"] < 0.50]
    assert all(row["landsat_quality_flag_canonical"] != "INSUFFICIENT" for row in land)


def test_m4c1_medium_quality_cell_not_rejected_by_ad_hoc_090() -> None:
    rows = _rows()
    artifact = {row["grid_id"]: row for row in json.loads(ARTIFACT.read_text(encoding="utf-8"))["grids"]}
    canonical_land = [row for row in rows if row["canonical_analyzable"]]
    assert all(artifact[row["grid_id"]]["analysis_status"] == "ANALYZABLE_LAND" for row in canonical_land)


def test_m4c1_sentinel_quality_reuses_m3a_contract() -> None:
    assert all(row["sentinel_quality_flag_canonical"] in {"HIGH", "MEDIUM", "LOW"} for row in _rows())


def test_m4c1_water_rule_unchanged() -> None:
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert all(grid["analysis_status"] == "NON_URBAN_WATER" for grid in artifact["grids"] if grid["water_fraction_grid"] >= 0.50)
