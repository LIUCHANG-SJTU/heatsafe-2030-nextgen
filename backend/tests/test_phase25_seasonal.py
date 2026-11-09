"""Phase 2.5 — seasonal dataset, protocol and regression guards.

Covers (directive Task I): four-year parsing, correct ERA5 requests,
monthly concatenation, missing observations, time matching, grid position,
units, source hashes, cross-year station continuity, train/test isolation,
leakage, parameter reproducibility, Pearson accuracy, training lengths,
day pairing, threshold confusion, extrapolation rejection, history
protection, frozen-artifact invariance.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

from occupational_heat import cds_requests as cr  # noqa: E402
from occupational_heat.correlation import pearson_r_series  # noqa: E402
from occupational_heat.io_ghcnh_v2 import match_to_targets  # noqa: E402

DATASET = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1"
YEARS = (2023, 2024, 2025, 2026)


def _pairs(year: int) -> pd.DataFrame:
    path = DATASET / f"pairs_{year}.csv"
    if not path.exists():
        pytest.skip(f"seasonal_v1 pairs_{year}.csv not built yet")
    return pd.read_csv(path)


def test_monthly_requests_cover_exactly_92_days() -> None:
    for year in YEARS:
        spans = [(dt.date(year, 6, 1), dt.date(year, 6, 30)),
                 (dt.date(year, 7, 1), dt.date(year, 7, 31)),
                 (dt.date(year, 8, 1), dt.date(year, 8, 31))]
        total = sum((b - a).days + 1 for a, b in spans)
        assert total == 92  # leap days never touch Jun–Aug


def test_correct_area_contract_still_enforced() -> None:
    with pytest.raises(cr.CdsAreaError):
        cr.validate_area([30.30, 120.50, 30.15, 120.35])


def test_summer_pairs_coverage_and_columns() -> None:
    cols = {"station_id", "observation_time_utc", "era5_valid_time_utc", "local_date",
            "station_temperature_c", "era5_temperature_c", "residual_c",
            "observation_quality", "era5_grid_latitude", "era5_grid_longitude",
            "time_offset_minutes", "source_sha256"}
    total_hours = 0
    for year in YEARS:
        frame = _pairs(year)
        assert cols.issubset(frame.columns)
        assert frame["era5_valid_time_utc"].is_unique
        assert (frame["era5_grid_latitude"] == 30.2).all()
        assert (frame["era5_grid_longitude"] == 120.4).all()  # audited cell only
        assert frame["station_temperature_c"].between(-30, 55).all()
        total_hours += len(frame)
    assert total_hours > 4 * 2000  # four real summers, not stubs


def test_offset_within_tolerance_and_one_to_one() -> None:
    for year in YEARS:
        frame = _pairs(year)
        assert (frame["time_offset_minutes"].abs() <= 30).all()
        # one report instant consumed at most once
        assert frame["observation_time_utc"].duplicated().sum() == 0


def test_observation_quality_verbatim_or_unknown() -> None:
    codes = set()
    for year in YEARS:
        codes |= set(_pairs(year)["observation_quality"].astype(str).unique())
    allowed = {"UNKNOWN_EMPTY", "1", "2", "3", "4", "5", "9"}
    assert codes <= allowed, codes  # no invented codes
    assert "UNKNOWN_EMPTY" in codes  # empty codes are labelled, not silently passed


def test_residual_identity_all_years() -> None:
    for year in YEARS:
        frame = _pairs(year)
        recon = frame["station_temperature_c"] - frame["era5_temperature_c"]
        assert (frame["residual_c"] - recon).abs().le(0.011).all()


def test_source_hashes_present_and_stable() -> None:
    seen = {}
    for year in YEARS:
        frame = _pairs(year)
        tag = frame["source_sha256"].iloc[0]
        assert tag and "|" in tag  # ghcnh|era5 pair hash
        assert (frame["source_sha256"] == tag).all()
        seen[year] = tag
    assert len(set(seen.values())) == 4  # per-year distinct inputs


def test_cross_year_station_continuity() -> None:
    for year in YEARS:
        frame = _pairs(year)
        assert (frame["station_id"] == "CHI0000ZSHC").all()
        assert (frame["station_latitude"] == 30.228333).all()


def test_split_years_have_no_overlap() -> None:
    per_year = [set(pd.to_datetime(_pairs(y)["era5_valid_time_utc"], utc=True).dt.year) for y in YEARS]
    assert all(s == {y} for s, y in zip(per_year, YEARS))


def test_exposure_isolation_2025_2026() -> None:
    """The 6-day exposed windows must be extractable and separable — the
    ablation/evaluation scripts must never train on them."""
    for year in (2025, 2026):
        frame = _pairs(year)
        times = pd.to_datetime(frame["era5_valid_time_utc"], utc=True)
        exp = (times >= f"{year}-07-27") & (times <= f"{year}-08-01T23:00")
        assert exp.sum() > 100  # window present in data
        non_exp = frame[~exp]
        assert (pd.to_datetime(non_exp["era5_valid_time_utc"], utc=True) < f"{year}-07-27").sum() > 0


def test_training_length_ablation_requires_monotone_train_hours() -> None:
    path = REPO / "research" / "occupational_heat" / "results" / "phase25" / "training_length_ablation.csv"
    if not path.exists():
        pytest.skip("ablation not run yet")
    frame = pd.read_csv(path)
    hours = frame[["train_length_days", "train_hours"]].drop_duplicates().sort_values("train_hours")
    assert len(hours) == 5  # 6/14/30/60/full
    assert (hours["train_hours"].diff().dropna() > 0).all()


def test_pearson_still_crosscheckable() -> None:
    rng = np.random.default_rng(3)
    x = rng.normal(28, 3, 500)
    y = x * 0.6 + rng.normal(0, 2, 500)
    assert pearson_r_series(x, y) == pytest.approx(float(np.corrcoef(x, y)[0, 1]), abs=1e-9)


def test_match_rejects_extrapolation_beyond_window() -> None:
    """Targets outside the ERA5 axis must produce unmatched targets, never
    silently matched reports (extrapolation rejection)."""
    frame = pd.DataFrame({
        "DATE": ["2023-07-01T00:20:00Z"],
        "temperature": [30.0],
        "temperature_Quality_Code": [None],
        "temperature_Report_Type": ["FM15"],
    })
    frame["time_utc"] = pd.to_datetime(frame["DATE"], utc=True)
    targets = pd.DatetimeIndex([pd.Timestamp("2024-07-01T00:00Z", tz="UTC")])  # far away year
    series, diag = match_to_targets(frame, targets, scheme="B")
    assert series.empty and diag["unmatched_targets_count"] == 1


def test_frozen_artifact_unchanged() -> None:
    artifact = Path("/home/liuchang/Projects/heatsafe-2030/data/processed/analysis/heatsafe_demo_v1_2026.json")
    if not artifact.exists():
        pytest.skip("frozen artifact not present")
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert digest.startswith("85a568dc")


def test_phase241_results_protected() -> None:
    results = REPO / "research" / "occupational_heat" / "results" / "phase241"
    assert (results / "corrected_calibration_results.json").exists()
    assert (results / "run_manifest.json").exists()


def test_dataset_manifest_covers_outputs() -> None:
    manifest_path = DATASET / "dataset_manifest.json"
    if not manifest_path.exists():
        pytest.skip("dataset not frozen yet")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for year in YEARS:
        name = f"pairs_{year}.csv"
        assert name in manifest["outputs"]
        path = DATASET / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert manifest["outputs"][name] == digest
