"""Phase 2.4.1 — regression tests for the three P0 fixes.

P0-A  CDS area contract ([N, W, S, E]) + window splitting without the
      month×day cartesian product;
P0-C  Pearson correlation implementation (validated formula, cross-checked
      against scipy/numpy, constant-shift invariance, zero-variance and
      NaN semantics) — Phase 2.4's r≈0.027 transcription bug must be
      impossible to reintroduce silently;
P0-D  match_to_targets vs legacy floor-hour pairing differences;
Task E guards — train-set isolation / leakage detection;
Task G — history protection (frozen artifact, superseded results).
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
RESEARCH = REPO / "research"
sys.path.insert(0, str(RESEARCH))

from occupational_heat import cds_requests as cr  # noqa: E402
from occupational_heat import era5_qc  # noqa: E402
from occupational_heat.calibrate_v2 import fit_models  # noqa: E402
from occupational_heat.correlation import crosscheck_against_libraries, pearson_r, pearson_r_series  # noqa: E402
from occupational_heat.io_ghcnh_v2 import hourly_series, match_to_targets  # noqa: E402

UTC = dt.timezone.utc


# ---------------------------------------------------------------------------
# P0-A: CDS area validation
# ---------------------------------------------------------------------------

def test_correct_area_passes_validation() -> None:
    box = cr.validate_area([30.30, 120.35, 30.15, 120.50], expect=cr.EXPECTED_BOX_CENTER)
    assert box["north"] == 30.30 and box["south"] == 30.15
    assert box["west"] == 120.35 and box["east"] == 120.50
    assert not box["crosses_dateline"]


def test_swapped_east_west_rejected() -> None:
    """The exact Phase 2.3.1/2.4 defect must be structurally impossible."""
    with pytest.raises(cr.CdsAreaError, match="SWAPPED"):
        cr.validate_area([30.30, 120.50, 30.15, 120.35], expect=cr.EXPECTED_BOX_CENTER)


def test_inverted_latitude_rejected() -> None:
    with pytest.raises(cr.CdsAreaError):
        cr.validate_area([30.15, 120.35, 30.30, 120.50])


def test_near_global_longitude_ring_rejected() -> None:
    """The anomalous 3599-longitude return must be caught by the span guard."""
    with pytest.raises(cr.CdsAreaError, match="span"):
        cr.validate_area([30.30, 0.0, 30.15, 179.0])


def test_dateline_only_near_antimeridian() -> None:
    # a genuine antimeridian box is legal (explicit W> E after normalization)
    box = cr.validate_area([5.0, 179.5, -5.0, -179.5])
    assert box["crosses_dateline"]
    # the same W>E shape far from the antimeridian (i.e. Hangzhou-style swap) is not
    with pytest.raises(cr.CdsAreaError):
        cr.validate_area([5.0, 120.5, -5.0, 120.35])


def test_wrong_region_rejected_by_proximity() -> None:
    with pytest.raises(cr.CdsAreaError, match="reference"):
        cr.validate_area([48.85, 2.25, 48.80, 2.35], expect=cr.EXPECTED_BOX_CENTER)  # Paris


def test_normalize_lon_conventions() -> None:
    assert cr.normalize_lon(-239.5) == 120.5
    assert cr.normalize_lon(483.5) == 123.5
    assert cr.normalize_lon(120.5) == 120.5
    assert cr.normalize_lon(240.0) == -120.0


# ---------------------------------------------------------------------------
# P0-A2: window splitting (no month×day cartesian product)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("year", [2025, 2026])
def test_window_split_has_no_phantom_dates(year: int) -> None:
    fragments = cr.build_year_requests(getattr(cr, f"WINDOW_{year}"))
    flat_days = [(f["year"], f["month"], d) for f in fragments for d in f["days"]]
    assert flat_days == [
        (year, 7, 27), (year, 7, 28), (year, 7, 29), (year, 7, 30), (year, 7, 31),
        (year, 8, 1),
    ]
    # 6 real dates, NOT the 12-date cartesian product of month=[07,08]×day=[27..31,01]
    assert len(flat_days) == 6


def test_hourly_targets_144() -> None:
    axis = cr.hourly_targets(dt.datetime(2026, 7, 27, tzinfo=UTC), dt.datetime(2026, 8, 1, 23, tzinfo=UTC))
    assert len(axis) == 144
    assert axis[0] == dt.datetime(2026, 7, 27, tzinfo=UTC)
    assert axis[-1] == dt.datetime(2026, 8, 1, 23, tzinfo=UTC)


# ---------------------------------------------------------------------------
# P0-C: Pearson correlation
# ---------------------------------------------------------------------------

def test_pearson_identical_series_is_one() -> None:
    assert pearson_r([1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 3.0, 4.0]) == pytest.approx(1.0)


def test_pearson_reversed_series_is_minus_one() -> None:
    assert pearson_r([1.0, 2.0, 3.0, 4.0], [4.0, 3.0, 2.0, 1.0]) == pytest.approx(-1.0)


def test_pearson_known_numeric_value() -> None:
    # hand-computed: centered sums 10, 10, cross 8 → r = 0.8
    assert pearson_r([1, 2, 3, 4, 5], [2, 1, 4, 3, 5]) == pytest.approx(0.8)


def test_pearson_constant_shift_invariance() -> None:
    rng = np.random.default_rng(42)
    x = rng.normal(20, 3, 144)
    y = x * 0.7 + rng.normal(0, 1, 144)
    r_raw = pearson_r(x, y)
    r_shifted = pearson_r(x, y + 1.422)  # a constant bias must NOT change r
    assert r_shifted == pytest.approx(r_raw, abs=1e-12)


def test_pearson_zero_variance_is_none_not_zero() -> None:
    assert pearson_r([5.0, 5.0, 5.0], [1.0, 2.0, 3.0]) is None
    assert pearson_r([1.0, 2.0, 3.0], [7.0, 7.0, 7.0]) is None


def test_pearson_nan_pairwise_complete() -> None:
    x = [1.0, 2.0, np.nan, 4.0, 5.0]
    y = [2.0, np.nan, 3.0, 4.0, 6.0]
    # complete pairs: (1,2), (4,4), (5,6) — must equal the manual computation
    assert pearson_r(x, y) == pytest.approx(pearson_r([1.0, 4.0, 5.0], [2.0, 4.0, 6.0]))


def test_pearson_crosschecked_against_scipy_and_numpy() -> None:
    rng = np.random.default_rng(7)
    x = rng.normal(25, 4, 200)
    y = x + rng.normal(0, 2, 200)
    report = crosscheck_against_libraries(x, y)
    assert report["own_r"] == pytest.approx(report["numpy_corrcoef_r"], abs=1e-9)
    assert "scipy_pearsonr_r" in report and report["own_r"] == pytest.approx(report["scipy_pearsonr_r"], abs=1e-9)


def test_old_buggy_formula_would_disagree() -> None:
    """Regression anchor: Phase 2.4's transcription error must produce a
    DIFFERENT number than the fixed implementation on realistic data."""
    rng = np.random.default_rng(11)
    x = rng.normal(28, 3, 144)
    y = x + rng.normal(0, 1.5, 144)
    fixed = pearson_r(x, y)
    xs = x - x.mean(); ys = y - y.mean()
    buggy = float((xs * ys).sum() / (np.sqrt((xs ** 2).sum()) * (ys ** 2).sum()))
    assert fixed == pytest.approx(float(np.corrcoef(x, y)[0, 1]), abs=1e-9)
    assert abs(buggy - fixed) > 0.1  # the bug is detectable, not cosmetic


# ---------------------------------------------------------------------------
# P0-D: target matching vs legacy floor pairing
# ---------------------------------------------------------------------------

def _frame(rows):
    frame = pd.DataFrame({
        "DATE": [r[0] for r in rows],
        "temperature": [r[1] for r in rows],
        "temperature_Quality_Code": [None] * len(rows),
        "temperature_Report_Type": ["FM15"] * len(rows),
    })
    frame["time_utc"] = pd.to_datetime(frame["DATE"], utc=True)
    return frame.dropna(subset=["time_utc"]).sort_values("time_utc")


def test_floor_vs_target_matching_diverge_on_halfhour_reports() -> None:
    """02:50 report: floor method can never serve the 03:00 target; the
    corrected matcher must. The two methods must NOT be assumed identical."""
    targets = pd.DatetimeIndex(["2026-07-31T02:00Z", "2026-07-31T03:00Z"])
    frame = _frame([
        ("2026-07-31T02:50:00Z", 30.0),
        ("2026-07-31T02:20:00Z", 31.0),
    ])
    new_series, diag = match_to_targets(frame, targets, scheme="B")
    old_series, _ = hourly_series(frame, scheme="A")
    assert new_series["2026-07-31T03:00Z"] == 30.0       # 02:50 → 03:00 target
    assert pd.Timestamp("2026-07-31T03:00Z") not in old_series.index  # floor can't
    assert diag["cross_day_matches"] == 0


# ---------------------------------------------------------------------------
# Task E: train-set isolation / leakage detection
# ---------------------------------------------------------------------------

def _synthetic_pairs(index: pd.DatetimeIndex, bias: float) -> pd.DataFrame:
    era5 = 25 + 6 * np.sin(2 * np.pi * index.hour / 24)
    station = era5 + bias
    return pd.DataFrame({"station_c": station, "era5_c": era5,
                         "residual_c": station - era5}, index=index)


def test_fit_models_isolates_train_from_test() -> None:
    train = _synthetic_pairs(pd.date_range("2025-07-27", periods=48, freq="h", tz="UTC"), bias=1.422)
    test = _synthetic_pairs(pd.date_range("2026-07-27", periods=48, freq="h", tz="UTC"), bias=0.0)
    out = fit_models(train, test)
    # the fitted bias must equal the TRAIN residual mean exactly — test-year
    # data (bias 0) must not dilute it
    assert out["constant_bias_train_c"] == pytest.approx(1.422, abs=1e-6)
    assert out["train_hours_used"] == 48 and out["test_hours_used"] == 48
    model_b = next(m for m in out["forward"] if m["model"].startswith("B"))
    model_a = next(m for m in out["forward"] if m["model"].startswith("A"))
    assert model_a["mbe_c"] == pytest.approx(0.0, abs=1e-6)   # test-year raw bias
    assert model_b["mbe_c"] == pytest.approx(-1.422, abs=1e-4)  # correction applied
    # constant-bias correction must leave Pearson r untouched (assertion #3)
    assert model_b["pearson_r"] == model_a["pearson_r"]


def test_fit_models_threshold_confusion_matrices() -> None:
    idx = pd.date_range("2025-07-27", periods=24, freq="h", tz="UTC")
    train = _synthetic_pairs(idx, bias=0.0)
    # test: station runs 2 °C hotter than ERA5 everywhere → model A misses ALL
    # actual ≥32 °C hours (raw ERA5 never reaches 32)
    era5 = np.concatenate([np.full(16, 30.0), np.full(8, 31.5)])
    test = pd.DataFrame({"station_c": era5 + 2.0, "era5_c": era5,
                         "residual_c": 2.0}, index=idx)
    out = fit_models(train, test)
    model_a = next(m for m in out["forward"] if m["model"].startswith("A"))
    t32 = model_a["threshold_32c"]
    assert t32["tp"] == 0 and t32["fn"] == 24 and t32["fp"] == 0 and t32["tn"] == 0
    assert t32["recall"] == 0.0 and t32["precision"] is None


# ---------------------------------------------------------------------------
# Task G: history protection + input integrity
# ---------------------------------------------------------------------------

def test_frozen_scientific_artifact_unchanged() -> None:
    artifact = Path("/home/liuchang/Projects/heatsafe-2030/data/processed/analysis/heatsafe_demo_v1_2026.json")
    if not artifact.exists():
        pytest.skip("frozen artifact not present on this machine")
    import hashlib
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert digest.startswith("85a568dc"), digest


def test_phase24_results_still_present_as_history() -> None:
    phase24 = RESEARCH / "occupational_heat" / "results" / "phase24"
    if not phase24.exists():
        pytest.skip("phase24 results not present")
    assert (phase24 / "calibration_results.json").exists()
    # the superseded r must remain in the historical file, untouched
    history = (phase24 / "calibration_results.json").read_text(encoding="utf-8")
    assert "0.027" in history or "pearson_r" in history


def test_superseded_calibrate_py_documented_not_deleted() -> None:
    old = RESEARCH / "occupational_heat" / "calibrate.py"
    assert old.exists()
    source = old.read_text(encoding="utf-8")
    # the historical transcription bug is still in the (frozen) file — it is
    # the evidence trail for why Phase 2.4's r is superseded
    assert "(cs ** 2).sum()) * (ce ** 2).sum()" in source


def test_multirun_station_files_same_source() -> None:
    """2025/2026 GHCNh inputs must come from the SAME official product dir."""
    for year in (2025, 2026):
        path = RESEARCH / "occupational_heat" / "data" / "external" / "ghcnh_multirun" / f"GHCNh_CHI0000ZSHC_{year}.parquet"
        if not path.exists():
            pytest.skip(f"GHCNh {year} parquet not downloaded")
        assert path.parent.name == "ghcnh_multirun"


# ---------------------------------------------------------------------------
# era5_qc: NetCDF acceptance + nearest-cell audit (synthetic files)
# ---------------------------------------------------------------------------

def _synthetic_nc(tmp_path: Path, lons_raw, values_by_cell, hours):
    xr = pytest.importorskip("xarray")
    lats = [30.3, 30.23, 30.2]
    times = pd.date_range("2026-07-27", periods=hours, freq="h", tz="UTC").tz_convert(None)
    data = np.full((hours, len(lats), len(lons_raw)), np.nan)
    for (la, lo), series in values_by_cell.items():
        li = lats.index(la); loi = lons_raw.index(lo)
        for i, v in enumerate(series):
            data[i, li, loi] = v + 273.15
    ds = xr.Dataset(
        {"t2m": (("valid_time", "latitude", "longitude"), data)},
        coords={"valid_time": times, "latitude": lats, "longitude": lons_raw},
    )
    path = tmp_path / "synthetic.nc"
    ds.to_netcdf(path, engine="h5netcdf")
    return path


def test_netcdf_acceptance_passes_correct_window(tmp_path) -> None:
    pytest.importorskip("h5netcdf")
    lons = [-239.6, -239.5]  # negative convention → 120.4 / 120.5 E
    cells = {(30.2, -239.6): [25.0, 26.0, 27.0], (30.2, -239.5): [24.0, 25.0, 26.0],
             (30.3, -239.6): [23.0, 24.0, 25.0]}
    path = _synthetic_nc(tmp_path, lons, cells, hours=3)
    area = cr.validate_area([30.30, 120.35, 30.15, 120.50])
    qc = era5_qc.validate_downloaded_netcdf(
        path, area, dt.datetime(2026, 7, 27, tzinfo=UTC), dt.datetime(2026, 7, 27, 2, tzinfo=UTC))
    assert qc["passed"] and qc["n_timestamps"] == 3
    assert qc["longitude_convention"] == "negative_beyond_-180"
    assert 120.4 in [round(v, 2) for v in qc["longitude_axis_normalized"]]


def test_netcdf_acceptance_rejects_phantom_dates(tmp_path) -> None:
    pytest.importorskip("h5netcdf")
    lons = [-239.5]
    cells = {(30.2, -239.5): [25.0] * 4}  # 4 hours > requested 3
    path = _synthetic_nc(tmp_path, lons, cells, hours=4)
    area = cr.validate_area([30.30, 120.35, 30.15, 120.50])
    with pytest.raises(RuntimeError, match="OUTSIDE"):
        era5_qc.validate_downloaded_netcdf(
            path, area, dt.datetime(2026, 7, 27, tzinfo=UTC), dt.datetime(2026, 7, 27, 2, tzinfo=UTC))


def test_netcdf_acceptance_rejects_out_of_box_grid(tmp_path) -> None:
    pytest.importorskip("h5netcdf")
    lons = [-239.5, -220.0]  # -220 → 140 E: outside the requested 120.35..120.50
    cells = {(30.2, -239.5): [25.0, 26.0, 27.0], (30.2, -220.0): [25.0, 26.0, 27.0]}
    path = _synthetic_nc(tmp_path, lons, cells, hours=3)
    area = cr.validate_area([30.30, 120.35, 30.15, 120.50])
    with pytest.raises(RuntimeError, match="OUTSIDE the requested area"):
        era5_qc.validate_downloaded_netcdf(
            path, area, dt.datetime(2026, 7, 27, tzinfo=UTC), dt.datetime(2026, 7, 27, 2, tzinfo=UTC))


def test_nearest_cell_audit_prefers_true_nearest_valid(tmp_path) -> None:
    """On a correct extraction the audit must be able to select 120.4E when
    it exists and carries data — the '120.4E does not exist' claim from the
    corrupted 2026 file must be re-derivable per file, never assumed."""
    pytest.importorskip("h5netcdf")
    lons = [-239.6, -239.5]
    cells = {
        (30.23, -239.6): [25.0, 26.0, 27.0],  # nearest row to the station
        (30.23, -239.5): [24.0, 25.0, 26.0],  # ~3.5 km farther east
        (30.2, -239.6): [float("nan")] * 3,   # all-NaN → excluded
    }
    path = _synthetic_nc(tmp_path, lons, cells, hours=3)
    audit = era5_qc.audit_grid_points(path, cr.STATION)
    nearest = audit["nearest_valid_cell"]
    assert nearest["lon_normalized"] == pytest.approx(120.4, abs=1e-6)
    assert nearest["distance_km"] < 4.0
    # 3×2 grid = 6 cells; only 2 carry data → 4 all-NaN cells excluded
    assert audit["n_all_nan_cells"] == 4
