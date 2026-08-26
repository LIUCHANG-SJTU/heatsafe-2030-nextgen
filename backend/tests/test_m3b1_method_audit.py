import json

import numpy as np

from app.config import PROJECT_DIR
from app.models.grid import ComponentModes, DataMode, derive_data_mode
from app.risk.vulnerability import PRIMARY_METHOD, age_composition_scores
from app.tools.method_audit import run_m3b1_audit


def test_full_real_gate_all_real_and_missing() -> None:
    all_real = {field: "REAL" for field in (
        "population", "vulnerability", "spatial_heat", "vegetation", "temporal_heat"
    )}
    assert derive_data_mode(all_real) == DataMode.REAL
    assert derive_data_mode({**all_real, "temporal_heat": "FIXTURE"}) == DataMode.MIXED
    assert derive_data_mode({**all_real, "population": "FIXTURE"}) == DataMode.MIXED
    incomplete = dict(all_real)
    incomplete.pop("temporal_heat")
    assert derive_data_mode(incomplete) == DataMode.MIXED


def test_zero_population_composition_is_zero() -> None:
    score, raw, child, elderly, status = age_composition_scores(
        np.array([0.0, 100.0]), np.array([0.0, 20.0]), np.array([0.0, 10.0])
    )
    assert raw[0] == child[0] == elderly[0] == 0
    assert status[0] == "NO_POPULATION"
    assert np.isfinite(score).all()


def test_processed_analysis_uses_gate_and_primary_method() -> None:
    run_m3b1_audit(PROJECT_DIR)
    artifact = json.loads(
        (PROJECT_DIR / "data/processed/analysis/heatsafe_pilot_real_2026_v2.json").read_text()
    )
    assert artifact["data_mode"] == derive_data_mode(artifact["component_modes"])
    assert artifact["analysis_version"] == "M3B.1"
    assert artifact["methods"]["vulnerability"] == PRIMARY_METHOD
    assert all(row["data_mode"] == artifact["data_mode"] for row in artifact["grids"])
