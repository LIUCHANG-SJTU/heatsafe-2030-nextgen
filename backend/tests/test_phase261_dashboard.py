"""Phase 2.6.1 — research_dashboard_v1.1 generator integration tests.

Runs the REAL generator (deterministic, local, no network) and audits its
output: provenance statuses, pairs-CSV evidence chain, model C recomputed
from train-only coefficients, and the release manifest's self-consistency.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
GEN = REPO / "scripts" / "phase26" / "build_research_dashboard_v11.py"
OUT = REPO / "research" / "occupational_heat" / "data_derived" / "research_dashboard_v1_1"
VENV_PY = Path("/home/liuchang/Projects/heatsafe-2030/.venv/bin/python")


@pytest.fixture(scope="module")
def build() -> dict:
    result = subprocess.run([str(VENV_PY), str(GEN)], capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stderr
    return json.loads((OUT / "research_dashboard_v1_1.json").read_text(encoding="utf-8"))


def test_provenance_statuses_are_explicit(build: dict) -> None:
    sources = build["meta"]["sources"]
    assert len(sources) >= 15
    statuses = {info["verification_status"] for info in sources.values()}
    assert statuses <= {"VERIFIED", "KNOWN_MISMATCH", "HASH_RECORDED_ONLY"}
    # verification must be real for the bulk of sources, not just recorded
    verified = [p for p, i in sources.items() if i["verification_status"] == "VERIFIED"]
    assert len(verified) >= 12
    # the known seasonal_v1 mismatch stays visible, never silent
    assert any(i["verification_status"] == "KNOWN_MISMATCH" for i in sources.values())
    assert any(k["id"] == "seasonal_v1_manifest_mismatch" for k in build["meta"]["known_issues"])


def test_pairs_csvs_in_evidence_chain(build: dict) -> None:
    sources = build["meta"]["sources"]
    pairs = [k for k in sources if k.endswith(".csv") and "pairs_20" in k]
    assert len(pairs) == 4, pairs
    for key in pairs:
        assert sources[key]["verification_status"] == "VERIFIED"


def test_source_hashes_match_disk(build: dict) -> None:
    for key, info in build["meta"]["sources"].items():
        path = Path(key) if key.startswith("/") else REPO / key
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == info["sha256"], key


def test_release_manifest_self_consistent(build: dict) -> None:
    release = json.loads((OUT / "release_manifest.json").read_text(encoding="utf-8"))
    for name, sha in release["outputs"].items():
        path = OUT / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, name
    frontend = REPO / "frontend" / "public" / "research" / "research_dashboard_v1_1.json"
    assert hashlib.sha256(frontend.read_bytes()).hexdigest() == release["frontend_copy"]["sha256"]
    # the inflated claim from v1 must NOT return
    assert release["verification_summary"].get("all_source_hashes_verified", "absent") in (None, "absent", False)


def test_model_c_recomputed_from_train_coefficients(build: dict) -> None:
    coef = build["calibration"]["harmonic_coefficients_train2023"]
    assert len(coef) == 3
    # coefficients come ONLY from 2023: refit them independently here and
    # require exact agreement — editing a test year must not move them
    rows_2023 = _pairs(2023)
    refit = _fit(rows_2023)
    assert [round(c, 5) for c in refit] == [round(c, 5) for c in coef]
    for year in ("2025", "2026"):
        models = build["years"][year]["metrics"]["full_summer"]
        c = models["C"]
        assert c["n_hours"] == build["years"][year]["sample_count"]
        recomputed = _metrics(_obs(year), _predict_c(year, refit))
        assert recomputed["mae_c"] == c["mae_c"]
        assert recomputed["pearson_r"] == c["pearson_r"]
        # C is close to but not a copy of B, and B stays the chosen model
        assert c["mae_c"] != models["B"]["mae_c"]
        assert build["years"][year]["chosen_model"] == "B"
    issue = next(k for k in build["meta"]["known_issues"] if k["id"] == "model_c_recomputed")
    assert issue["status"] == "recomputed_disclosed"


def _mod():
    import importlib.util
    spec = importlib.util.spec_from_file_location("brd", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _pairs(year: int):
    import csv
    path = REPO / "research/occupational_heat/data_derived/seasonal_v1" / f"pairs_{year}.csv"
    return list(csv.DictReader(path.open(encoding="utf-8")))


def _obs(year: int):
    return [float(r["station_temperature_c"]) for r in _pairs(year)]


def _fit(rows):
    return _mod().fit_harmonic(rows)


def _predict_c(year, coef):
    return _mod().predict_c(_pairs(year), coef)


def _metrics(obs, pred):
    return _mod().metrics_block(obs, pred)


def test_baseline_keys_are_full_paths_not_basenames() -> None:
    """Two files sharing a basename must not collapse onto one expectation."""
    mod = _mod()
    sources = mod.Sources()
    sources.load_expected_baseline()
    keys = list(sources._expected)
    assert all("/" in k for k in keys), "an expectation key has no directory"
    assert len(keys) == len(set(keys))
    # the frozen artifact is pinned by its FULL 64-char sha, not a prefix
    frozen_key = next(k for k in keys if k.endswith("heatsafe_demo_v1_2026.json"))
    assert sources._expected[frozen_key] == (
        "85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da"
    )


def test_baseline_comes_from_git_not_working_tree(tmp_path: Path) -> None:
    """Editing the on-disk manifest must NOT change the expected hashes."""
    mod = _mod()
    before = mod.Sources()
    before.load_expected_baseline()
    manifest = REPO / "research/occupational_heat/data_derived/seasonal_v1/dataset_manifest.json"
    original = manifest.read_text(encoding="utf-8")
    try:
        manifest.write_text(original.replace("fe18dcb", "deadbeef"), encoding="utf-8")
        after = mod.Sources()
        after.load_expected_baseline()
        assert before._expected == after._expected
    finally:
        manifest.write_text(original, encoding="utf-8")


def test_train_year_is_descriptive_only(build: dict) -> None:
    y23 = build["years"]["2023"]
    assert y23["role"] == "training"
    assert set(y23["metrics"]) == {"in_sample_training_descriptive"}


def test_timeseries_strictly_increasing(build: dict) -> None:
    for year, entry in build["years"].items():
        ts = entry["timeseries"]
        assert all(ts[i]["t"] < ts[i + 1]["t"] for i in range(len(ts) - 1)), year
        assert entry["sample_count"] == len(ts)


def test_shielded_mismatch_detection(tmp_path: Path) -> None:
    """A tampered source must make the generator refuse to publish."""
    # quick harness: call _register logic through the module with a fake expectation
    sys.path.insert(0, str(GEN.parent))
    import importlib.util

    spec = importlib.util.spec_from_file_location("brd", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # noqa: F841 — imports expose Sources
    sources = mod.Sources()
    target = tmp_path / "probe.json"
    target.write_text("{}")
    # expectations are keyed by the path the generator registers, not basename
    sources._expected[str(target)] = "0" * 64
    with pytest.raises(SystemExit):
        sources.read_json(target, "probe", [])
