#!/usr/bin/env python3
"""Phase 2.5 Task B — build the frozen four-summer paired dataset
`seasonal_v1` (station reports ↔ ERA5-Land point series, hour-aligned by
Phase 2.4.1's match_to_targets; nothing cleaned away silently).

Design fixed BEFORE running any Phase 2.5 experiment:
  study window  Jun 01 – Aug 31 each year (UTC axis), years 2023–2026
  ERA5 cell     30.2N/120.4E ONLY (the audited nearest valid cell;
                120.5 rows are dropped explicitly)
  matching      match_to_targets scheme B (±30 min, one-to-one,
                deterministic ties) against the ERA5 hourly axis
  honesty       unmatched targets and per-year coverage are recorded,
                not dropped; QC codes verbatim (empty → UNKNOWN_EMPTY)

Outputs under research/occupational_heat/data_derived/seasonal_v1/:
  pairs_<year>.csv          one row per matched hour (18-column contract)
  unmatched_<year>.csv      ERA5 target hours with no admissible report
  dataset_manifest.json     input/output SHAs, config, git HEAD
  validation_report.json    the 7 programmatic checks (must all pass)
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import pandas as pd  # noqa: E402

from occupational_heat.io_ghcnh_v2 import match_to_targets, read_ghcnh_parquet  # noqa: E402

DATA = REPO / "research" / "occupational_heat" / "data" / "external" / "ghcnh_multirun"
RAW_ERA5 = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1" / "raw_era5"
OUT = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1"
YEARS = (2023, 2024, 2025, 2026)
LOCAL_TZ = "Asia/Shanghai"
STATION_ID = "CHI0000ZSHC"
STATION = {"lat": 30.228333, "lon": 120.431667}
ERA5_CELL = {"lat": 30.2, "lon": 120.4}
COLUMNS = ["station_id", "observation_time_utc", "era5_valid_time_utc", "local_date",
           "local_hour", "station_temperature_c", "era5_temperature_c", "residual_c",
           "observation_quality", "report_type", "source_product", "source_version",
           "station_latitude", "station_longitude", "era5_grid_latitude",
           "era5_grid_longitude", "time_offset_minutes", "source_sha256"]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_year(year: int) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    gh_path = DATA / f"GHCNh_{STATION_ID}_{year}.parquet"
    era5_path = RAW_ERA5 / f"era5_summer_{year}_hourly.csv"
    gh = read_ghcnh_parquet(gh_path)
    era5 = pd.read_csv(era5_path, index_col=0, parse_dates=True)["t2m_c"]
    era5.index = pd.DatetimeIndex(era5.index, tz="UTC")

    targets = era5.index
    matched, diag = match_to_targets(gh, targets, scheme="B")
    qc_col = "temperature_Quality_Code"
    rt_col = "temperature_Report_Type"

    rows = []
    for target in targets:
        if target not in matched.index:
            continue
        value = float(matched.loc[target])
        rows.append({
            "station_id": STATION_ID,
            "observation_time_utc": None,  # filled from the matching trace
            "era5_valid_time_utc": target.isoformat().replace("+00:00", "Z"),
            "local_date": target.tz_convert(LOCAL_TZ).date().isoformat(),
            "local_hour": int(target.tz_convert(LOCAL_TZ).hour),
            "station_temperature_c": round(value, 2),
            "era5_temperature_c": round(float(era5.loc[target]), 3),
            "residual_c": round(value - float(era5.loc[target]), 3),
            "observation_quality": "UNKNOWN_EMPTY",  # trace-level join below
            "report_type": None,
            "source_product": "GHCNh (noaa-ghcnh-pds) × ERA5-Land reanalysis-era5-land-timeseries",
            "source_version": "seasonal_v1",
            "station_latitude": STATION["lat"],
            "station_longitude": STATION["lon"],
            "era5_grid_latitude": ERA5_CELL["lat"],
            "era5_grid_longitude": ERA5_CELL["lon"],
            "time_offset_minutes": None,
            "source_sha256": f"{sha256(gh_path)[:16]}|{sha256(era5_path)[:16]}",
            "_qc": None, "_rt": None, "_obs": None, "_off": None,
        })

    # trace-level join: observation instant, QC, report type, offset
    # (keys normalised to Timestamps — trace stores str(Timestamp), rows
    # store ISO strings; format mismatch dropped every row in draft v1)
    trace_by_target = {pd.Timestamp(t["target_utc"]): t for t in diag["trace"] if t.get("matched")}
    kept = []
    for row, target in zip(rows, [t for t in targets if t in matched.index]):
        trace = trace_by_target.get(target)
        if trace is None:
            continue
        row["observation_time_utc"] = trace["report_time_utc"]
        row["_qc"] = trace.get("quality_code")
        row["_rt"] = trace.get("report_type")
        row["_off"] = trace.get("offset_min")
        kept.append(row)

    # final quality annotation from the raw frame (trace carries only
    # FM15/FM16 classification; QC codes must come from the file itself)
    gh_indexed = gh.set_index("time_utc")
    for row in kept:
        obs = pd.Timestamp(row["observation_time_utc"])
        code = gh_indexed.loc[obs, qc_col] if obs in gh_indexed.index else None
        if isinstance(code, pd.Series):  # duplicate report instants: take first
            code = code.iloc[0]
        row["observation_quality"] = (
            "UNKNOWN_EMPTY" if code is None or pd.isna(code) or str(code).strip() == ""
            else str(code))
        row["report_type"] = row.pop("_rt")
        row["time_offset_minutes"] = row.pop("_off")
        row.pop("_qc", None)

    pairs = pd.DataFrame(kept, columns=COLUMNS)
    unmatched = pd.DataFrame({
        "era5_valid_time_utc": [t["target_utc"] for t in diag["trace"] if not t["matched"]],
        "reason": ["no_admissible_report_within_±30min"] * diag["unmatched_targets_count"],
    })
    meta = {
        "year": year,
        "era5_hours": int(len(targets)),
        "matched_hours": int(len(pairs)),
        "unmatched_hours": int(diag["unmatched_targets_count"]),
        "local_date_count": int(pairs["local_date"].nunique()) if len(pairs) else 0,
        "coverage_fraction": round(len(pairs) / len(targets), 4) if len(targets) else 0.0,
        "max_offset_min": diag["max_offset_min"],
        "cross_day_matches": diag["cross_day_matches"],
    }
    return pairs, unmatched, meta


def validate(pairs_by_year: dict, era5_paths: dict) -> dict:
    checks = {}
    all_pairs = pd.concat(pairs_by_year.values())
    checks["pair_time_uniqueness"] = bool(all_pairs["era5_valid_time_utc"].is_unique)
    # observation-report single use: matched offsets distinct reports —
    # match_to_targets is one-to-one by construction; verify no report instant reused
    checks["observation_report_single_use"] = bool(
        all_pairs.assign(o=all_pairs["observation_time_utc"].astype(str))
                 .groupby(["observation_time_utc"]).size().max() == 1)
    joined = all_pairs.copy()
    joined["era5_time"] = pd.to_datetime(joined["era5_valid_time_utc"], utc=True)
    joined["obs_time"] = pd.to_datetime(joined["observation_time_utc"], utc=True)
    checks["same_instant_alignment"] = bool((joined["obs_time"] - joined["era5_time"]).abs().max().total_seconds() <= 30 * 60)
    checks["units_consistent_c"] = bool(
        joined["station_temperature_c"].between(-30, 55).all() and joined["era5_temperature_c"].between(-30, 55).all())
    checks["grid_cell_correct"] = bool(
        (joined["era5_grid_latitude"] == ERA5_CELL["lat"]).all() and (joined["era5_grid_longitude"] == ERA5_CELL["lon"]).all())
    checks["residual_identity"] = bool(
        (joined["residual_c"] - (joined["station_temperature_c"] - joined["era5_temperature_c"])).abs().le(0.01).all())
    # no overlap across split years (temporal leakage guard)
    year_sets = [set(pd.to_datetime(p["era5_valid_time_utc"], utc=True).dt.year) for p in pairs_by_year.values()]
    checks["no_year_overlap"] = bool(all(len(s) == 1 for s in year_sets))
    return {k: {"passed": v} for k, v in checks.items()}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pairs_by_year, meta = {}, {}
    for year in YEARS:
        pairs, unmatched, m = build_year(year)
        pairs.to_csv(OUT / f"pairs_{year}.csv", index=False)
        unmatched.to_csv(OUT / f"unmatched_{year}.csv", index=False)
        pairs_by_year[year] = pairs
        meta[year] = m
        print(f"{year}: matched {m['matched_hours']}/{m['era5_hours']} "
              f"({m['coverage_fraction']:.1%}), {m['local_date_count']} local dates, "
              f"max_offset {m['max_offset_min']} min")

    report = validate(pairs_by_year, None)
    all_passed = all(v["passed"] for v in report.values())
    report["all_passed"] = all_passed
    # Phase 2.5.1: write every recorded file BEFORE hashing it. The previous
    # order hashed validation_report.json and then overwrote it, so the
    # manifest hash could not match the file on disk.
    (OUT / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    git_head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
    manifest = {
        "dataset": "seasonal_v1",
        "git_head": git_head,
        "git_head_meaning": "HEAD when the manifest was written; the commit that contains this manifest is the child of this hash",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "config": {"window": "Jun01-Aug31 (UTC)", "years": list(YEARS),
                   "era5_cell": ERA5_CELL, "matching": "match_to_targets scheme B",
                   "local_tz": LOCAL_TZ, "columns": COLUMNS},
        "inputs": {p.name: sha256(p) for p in sorted(DATA.glob("*.parquet"))},
        "era5_raw": {p.name: sha256(p) for p in sorted(RAW_ERA5.glob("*")) if p.is_file()},
        "outputs": {p.name: sha256(p) for p in sorted(OUT.glob("*")) if p.is_file() and p.name != "dataset_manifest.json"},
        "coverage": {str(y): meta[y] for y in YEARS},
    }
    (OUT / "dataset_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("validation:", json.dumps(report, ensure_ascii=False))
    if not all_passed:
        print("VALIDATION FAILED — dataset NOT frozen", file=sys.stderr)
        sys.exit(5)
    print("seasonal_v1 FROZEN")


if __name__ == "__main__":
    main()
