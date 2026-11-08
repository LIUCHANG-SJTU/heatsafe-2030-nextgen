"""Phase 2.3 — GHCNh official-product tests (synthetic + real-file smoke)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

RESEARCH = Path(__file__).resolve().parents[2] / "research"
sys.path.insert(0, str(RESEARCH))

from occupational_heat.io_ghcnh_v2 import hourly_series, read_ghcnh_parquet  # noqa: E402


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
