#!/usr/bin/env python3
"""Phase 2.5 Task A2 — GHCNh four-year summer data quality audit.

For each year 2023–2026, over the study window Jun 01 – Aug 31 (UTC,
92 calendar days + boundary padding read), report WITHOUT cleaning away
problems:
  * raw report count, valid temperature / dew-point counts
  * valid UTC days actually covered (92 calendar days ≠ 92 valid days)
  * report-time-of-day distribution (observation frequency/regime)
  * report types and temperature quality codes (verbatim; empty QC is
    recorded as UNKNOWN, never silently equated with "passed")
  * station metadata present in the files, cross-year continuity

Writes research/occupational_heat/results/phase25/ghcnh_summer_audit.json
and prints a compact summary. Read-only over data/external.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import pandas as pd  # noqa: E402

from occupational_heat.io_ghcnh_v2 import read_ghcnh_parquet  # noqa: E402

DATA = REPO / "research" / "occupational_heat" / "data" / "external" / "ghcnh_multirun"
RESULTS = REPO / "research" / "occupational_heat" / "results" / "phase25"
YEARS = (2023, 2024, 2025, 2026)
SUMMER_START, SUMMER_END = (6, 1), (8, 31)
# read one extra day on each side for local-date boundary handling
PAD_DAYS = 1


def audit_year(year: int) -> dict:
    frame = read_ghcnh_parquet(DATA / f"GHCNh_CHI0000ZSHC_{year}.parquet")
    start = dt.datetime(year, *SUMMER_START, tzinfo=dt.timezone.utc) - dt.timedelta(days=PAD_DAYS)
    end = dt.datetime(year, *SUMMER_END, 23, 59, 59, tzinfo=dt.timezone.utc) + dt.timedelta(days=PAD_DAYS)
    win = frame[(frame["time_utc"] >= pd.Timestamp(start)) & (frame["time_utc"] <= pd.Timestamp(end))]

    valid_t = win.dropna(subset=["temperature"])
    valid_d = win.dropna(subset=["dew_point_temperature"]) if "dew_point_temperature" in win else win.iloc[0:0]
    hour_dist = Counter(valid_t["time_utc"].dt.hour.tolist())
    qc_codes = Counter(
        str(v) if pd.notna(v) and str(v).strip() != "" else "UNKNOWN_EMPTY"
        for v in valid_t.get("temperature_Quality_Code", pd.Series([None] * len(valid_t)))
    )
    report_types = Counter(str(v) for v in valid_t.get("temperature_Report_Type", pd.Series([None] * len(valid_t))))
    covered_days = sorted(set(valid_t["time_utc"].dt.date.tolist()))
    calendar_days = ((pd.Timestamp(end) - pd.Timestamp(start)).days + 1)

    dupes = int(valid_t.duplicated(subset=["time_utc"]).sum())
    meta = {c: (None if valid_t[c].isna().all() else str(valid_t[c].dropna().iloc[0]))
            for c in ("STATION_NAME", "lat", "lon", "elevation", "climate_region") if c in win.columns}

    return {
        "year": year,
        "file_reports_total": int(len(frame)),
        "window_read": [str(start), str(end)],
        "calendar_days_in_read": calendar_days,
        "raw_reports_in_window": int(len(win)),
        "valid_temperature_reports": int(len(valid_t)),
        "valid_dewpoint_reports": int(len(valid_d)),
        "valid_utc_days_covered": len(covered_days),
        "missing_utc_days": calendar_days - len(covered_days),
        "first_valid": str(valid_t["time_utc"].min()) if len(valid_t) else None,
        "last_valid": str(valid_t["time_utc"].max()) if len(valid_t) else None,
        "duplicate_hour_reports": dupes,
        "hour_of_day_distribution": {str(h): hour_dist.get(h, 0) for h in range(24)},
        "temperature_quality_codes": dict(qc_codes),
        "report_types": dict(report_types),
        "station_metadata": meta,
    }


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    audits = [audit_year(y) for y in YEARS]
    continuity = {
        "same_station_name_all_years": len({a["station_metadata"].get("STATION_NAME") for a in audits}) == 1,
        "same_coords_all_years": len({(a["station_metadata"].get("lat"), a["station_metadata"].get("lon")) for a in audits}) == 1,
    }
    payload = {"station_id": "CHI0000ZSHC", "study_window": "Jun 01 – Aug 31 (UTC), +1-day read padding",
               "years": audits, "cross_year_continuity": continuity,
               "qc_interpretation": "NOAA GHCNh quality-code semantics UNVERIFIED against official documentation in this audit; empty/absent codes are recorded as UNKNOWN_EMPTY and are NOT evidence of passing QC."}
    (RESULTS / "ghcnh_summer_audit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    for a in audits:
        print(f"{a['year']}: reports={a['raw_reports_in_window']} validT={a['valid_temperature_reports']} "
              f"days={a['valid_utc_days_covered']}/{a['calendar_days_in_read']} "
              f"hours={sorted(int(k) for k, v in a['hour_of_day_distribution'].items() if v > 0)} "
              f"QC={a['temperature_quality_codes']}")
    print("continuity:", continuity)


if __name__ == "__main__":
    main()
