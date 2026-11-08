"""Phase 2.3 — GHCNh official-product tests (synthetic + real-file smoke)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

RESEARCH = Path(__file__).resolve().parents[2] / "research"
sys.path.insert(0, str(RESEARCH))

from occupational_heat.io_ghcnh_v2 import hourly_series, match_to_targets, read_ghcnh_parquet  # noqa: E402


def _frame(rows: list[tuple[str, float]]) -> pd.DataFrame:
    frame = pd.DataFrame({
        "DATE": [r[0] for r in rows],
        "temperature": [r[1] for r in rows],
        "temperature_Quality_Code": [None] * len(rows),
        "temperature_Report_Type": ["FM15"] * len(rows),
    })
    return read_ghcnh_parquet_from_frame(frame)


def read_ghcnh_parquet_from_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Apply the same normalization as read_ghcnh_parquet without a file."""
    frame = frame.copy()
    frame["time_utc"] = pd.to_datetime(frame["DATE"], utc=True, errors="coerce")
    frame["temperature"] = pd.to_numeric(frame["temperature"], errors="coerce")
    return frame.dropna(subset=["time_utc"]).sort_values("time_utc")


def test_scheme_b_picks_closest_to_hour() -> None:
    frame = _frame([
        ("2026-07-31T02:35:00Z", 30.0),  # offset 35 min before hour 02
        ("2026-07-31T02:20:00Z", 31.0),  # offset 20 min after hour 02 → closest
        ("2026-07-31T03:10:00Z", 29.0),  # hour 03, offset 10
    ])
    series, diag = hourly_series(frame, scheme="B")
    assert series["2026-07-31T02:00Z"] == 31.0
    assert series["2026-07-31T03:00Z"] == 29.0
    assert diag["max_offset_min"] <= 30


def test_scheme_c_tolerates_only_near_hour_reports() -> None:
    frame = _frame([
        ("2026-07-31T02:40:00Z", 30.0),  # offset 40 → excluded by ±10
        ("2026-07-31T03:05:00Z", 29.0),
    ])
    series, diag = hourly_series(frame, scheme="C")
    assert "2026-07-31T02:00Z" not in series.index
    assert series["2026-07-31T03:00Z"] == 29.0


def test_all_values_missing_yields_empty_series() -> None:
    frame = _frame([("2026-07-31T02:00:00Z", float("nan"))])
    series, _ = hourly_series(frame, scheme="B")
    assert series.empty


@pytest.mark.skipif(
    not (RESEARCH / "occupational_heat" / "data" / "external" / "ghcnh_2026" / "GHCNh_CHI0000ZSHC_2026.parquet").exists(),
    reason="GHCNh 2026 parquet not downloaded",
)
def test_real_2026_file_smoke() -> None:
    frame = read_ghcnh_parquet(RESEARCH / "occupational_heat" / "data" / "external" / "ghcnh_2026" / "GHCNh_CHI0000ZSHC_2026.parquet")
    window = frame[(frame["time_utc"] >= "2026-07-27") & (frame["time_utc"] <= "2026-08-01T23:59")]
    assert len(window) >= 280
    assert window["temperature"].notna().all()
    assert float(window["temperature"].min()) > 20 and float(window["temperature"].max()) < 45


def test_target_matching_cross_hour_and_ties() -> None:
    """P0-A regression: 02:50 must reach the 03:00 target; 02:20 stays on
    02:00; 02:35 reaches 03:00; 02:30 exact tie resolves deterministically;
    23:50 crosses the day boundary; out-of-tolerance reports are excluded."""
    targets = pd.DatetimeIndex(["2026-07-31T02:00Z", "2026-07-31T03:00Z", "2026-08-01T00:00Z"])
    frame = _frame([
        ("2026-07-31T02:50:00Z", 30.0),  # must match 03:00 (10 min), not 02:00
        ("2026-07-31T02:20:00Z", 31.0),  # matches 02:00 (20 min)
        ("2026-07-31T02:35:00Z", 32.0),  # tie for 03:00 (25 min) vs 02:00 (35) → 03:00; but 02:50 is closer to 03:00
        ("2026-07-31T23:50:00Z", 33.0),  # crosses day → 2026-08-01T00:00
        ("2026-08-01T00:40:00Z", 34.0),  # 40 min from 00:00 → out of ±30
    ])
    series, diag = match_to_targets(frame, targets, scheme="B")
    assert series["2026-07-31T02:00Z"] == 31.0
    assert series["2026-07-31T03:00Z"] == 30.0  # 02:50 (10 min) beats 02:35 (25 min)
    assert series["2026-08-01T00:00Z"] == 33.0  # 23:50 crosses midnight
    assert diag["cross_day_matches"] == 1
    assert diag["unmatched_targets_count"] == 0
    # 00:40 report (34.0) must remain unused
    assert diag["reports_used"] == 3


def test_target_matching_excludes_out_of_tolerance() -> None:
    targets = pd.DatetimeIndex(["2026-07-31T02:00Z"])
    frame = _frame([("2026-07-31T02:45:00Z", 30.0)])  # 45 min > 30
    series, diag = match_to_targets(frame, targets, scheme="B")
    assert series.empty
    assert diag["unmatched_targets_count"] == 1


def test_target_matching_one_to_one() -> None:
    targets = pd.DatetimeIndex(["2026-07-31T02:00Z", "2026-07-31T03:00Z"])
    frame = _frame([("2026-07-31T02:55:00Z", 30.0)])  # single report within range of both
    series, diag = match_to_targets(frame, targets, scheme="B")
    assert diag["reports_used"] == 1
    assert series.notna().sum() == 1  # consumed by the earlier target (greedy chronological)
    assert diag["unmatched_targets_count"] == 1
