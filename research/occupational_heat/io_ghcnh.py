"""Phase 2.2 — LEGACY ISD / Global Hourly reader (NOT GHCNh!).

PHASE 2.3 CORRECTION: the noaa-global-hourly-pds S3 bucket this parser reads
is the DISCONTINUED ISD / Global Hourly product (last update 2025-08-24),
NOT the Global Historical Climatology Network-hourly (GHCNh). The official
GHCNh lives at S3 noaa-ghcnh-pds with Parquet files; use io_ghcnh_v2.py for
it. This module is retained as the versioned parser for the Phase 2.2
historical baseline (2025 ISD data), kept under its original interface for
reproducibility of past experiments.

Parses the ISD-style packed fields:
  TMP = value,quality  (value in tenths of °C, 9999 = missing)
  DEW = value,quality  (tenths of °C)
  WND = direction,quality_code,type,speed(tenths m/s),speed_quality

Hourly subsampling: ISD rows are report-type mixed (FM-12 SYNOP,
FM-15 METAR, FM-16 SPECI). For hourly pairing we keep, per UTC hour, the
highest-priority report of that hour (FM-15 > FM-12 > FM-16) — SPECI are
non-hourly specials and would double-count. Validity flags are preserved,
never silently dropped.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

_REPORT_PRIORITY = {"FM-15": 3, "FM-12": 2, "FM-16": 1}
_MISSING = "9999"


@dataclass(frozen=True)
class StationRecord:
    time_utc: str          # ISO minute resolution, as reported
    hour_utc: str          # YYYY-MM-DDTHH  (pairing key)
    report_type: str
    air_temp_c: float | None
    dewpoint_c: float | None
    wind_speed_ms: float | None
    quality_control: str
    temp_quality_flag: str


def _temp(value: str, scale: float = 0.1) -> float | None:
    if value == _MISSING or value == "":
        return None
    return round(int(value) * scale, 2)


def read_ghcnh(csv_path: Path) -> list[StationRecord]:
    """Parse a GHCNh yearly CSV into prioritized hourly records."""
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    by_hour: dict[str, StationRecord] = {}
    for row in rows:
        report = row.get("REPORT_TYPE", "").strip()
        priority = _REPORT_PRIORITY.get(report)
        if priority is None:
            continue
        tmp_parts = row.get("TMP", "9999,9").split(",")
        dew_parts = row.get("DEW", "9999,9").split(",")
        wnd_parts = row.get("WND", "9999,9,9,9999,9").split(",")
        time = row["DATE"]
        hour = time[:13]
        record = StationRecord(
            time_utc=time,
            hour_utc=hour,
            report_type=report,
            air_temp_c=_temp(tmp_parts[0]),
            dewpoint_c=_temp(dew_parts[0]),
            wind_speed_ms=_temp(wnd_parts[3]) if len(wnd_parts) > 3 else None,
            quality_control=row.get("QUALITY_CONTROL", ""),
            temp_quality_flag=tmp_parts[1] if len(tmp_parts) > 1 else "9",
        )
        existing = by_hour.get(hour)
        if existing is None or priority > _REPORT_PRIORITY[existing.report_type]:
            by_hour[hour] = record
    return sorted(by_hour.values(), key=lambda r: r.time_utc)


def summarize(records: list[StationRecord]) -> dict:
    total = len(records)
    valid = [r for r in records if r.air_temp_c is not None]
    return {
        "hours_total": total,
        "temp_valid": len(valid),
        "temp_missing": total - len(valid),
        "missing_rate": round((total - len(valid)) / total, 4) if total else None,
        "dewpoint_valid": sum(1 for r in records if r.dewpoint_c is not None),
        "wind_valid": sum(1 for r in records if r.wind_speed_ms is not None),
        "report_types": sorted({r.report_type for r in records}),
    }
