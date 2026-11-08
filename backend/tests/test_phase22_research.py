"""Phase 2.2 — research module tests (pure unit; no network)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

RESEARCH = Path(__file__).resolve().parents[2] / "research"
sys.path.insert(0, str(RESEARCH))

from occupational_heat.validate import metrics, pair_hourly  # noqa: E402
from occupational_heat.work_windows import pairwise_contrast, window_exposure  # noqa: E402


def test_pairing_and_metrics() -> None:
    idx = pd.date_range("2025-07-27", periods=48, freq="h", tz="UTC")
    station = pd.Series([20 + 6 * ((h % 24) / 24 * 3.14159 % 1) for h, _ in enumerate(idx)], index=idx)
    era5 = station - 1.5
    pairing = pair_hourly(station, era5)
    result = metrics(pairing.pairs, pairing.n_eff)
    assert pairing.n_pairs == 48
    assert abs(result["mean_bias_error_c"] - 1.5) < 0.01  # residual = station - era5; era5 runs 1.5 colder
    assert result["pearson_r"] > 0.99


def test_pairing_handles_missing_hours() -> None:
    idx = pd.date_range("2025-07-27", periods=24, freq="h", tz="UTC")
    station = pd.Series([30.0] * 24, index=idx)
    era5 = pd.Series([29.0] * 20, index=idx[:20])
    pairing = pair_hourly(station, era5)
    assert pairing.n_pairs == 20


def test_work_window_beijing_time_and_thresholds() -> None:
    # 05:00-07:00 UTC == 13:00-15:00 local → falls in the afternoon window
    idx = pd.date_range("2025-07-27 05:00", periods=3, freq="h", tz="UTC")
    series = pd.Series([34.0, 34.0, 36.0], index=idx)
    table = window_exposure(series)
    afternoon = table[table["window"] == "afternoon_1300_1700"]
    assert len(afternoon) == 1
    assert int(afternoon.iloc[0]["n_hours"]) == 3
    assert int(afternoon.iloc[0]["hours_ge_35c"]) == 1


def test_contrast_scope_marker() -> None:
    idx = pd.date_range("2025-07-27", periods=24, freq="h", tz="UTC")
    series = pd.Series([30.0] * 24, index=idx)
    table = window_exposure(series)
    contrast = pairwise_contrast(table, "standard_0800_1200", "early_0600_1000")
    assert "no health-risk" in contrast["scope"]


@pytest.mark.skipif(
    not (RESEARCH / "occupational_heat" / "data" / "external" / "noaa_ghcnh" / "58457099999_2025.csv").exists(),
    reason="GHCNh 2025 file not downloaded",
)
def test_ghcnh_reader_real_file() -> None:
    from occupational_heat.io_ghcnh import read_ghcnh, summarize

    records = read_ghcnh(RESEARCH / "occupational_heat" / "data" / "external" / "noaa_ghcnh" / "58457099999_2025.csv")
    summary = summarize(records)
    assert summary["hours_total"] > 5000
    assert summary["missing_rate"] < 0.01
    assert "FM-15" in summary["report_types"]
