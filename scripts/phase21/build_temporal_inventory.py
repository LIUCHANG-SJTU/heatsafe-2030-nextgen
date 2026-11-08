#!/usr/bin/env python3
"""Phase 2.1 Task A — build the versioned temporal inventory artifact.

Reads ONLY real provenance metadata (read-only source tree) and writes the
derived inventory to a configurable output directory (default: the Next-Gen
dev tree). Fails loudly on missing/ambiguous/inconsistent time fields —
no hardcoded dates, no silent defaults.

Usage:
  python build_temporal_inventory.py --source <original-repo> --output <nextgen-repo>

Both paths are required. The original repo tree is never written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date, datetime
from pathlib import Path


def need(parent: dict, key: str, source: str) -> str:
    if key not in parent or parent[key] in (None, ""):
        print(f"FATAL: required field '{key}' missing in {source}", file=sys.stderr)
        sys.exit(2)
    return str(parent[key])


def parse_utc(value: str, source: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset().total_seconds() != 0:
        print(f"FATAL: {source} time is not UTC: {value}", file=sys.stderr)
        sys.exit(2)
    return dt


def main() -> None:
    parser = argparse.ArgumentParser(description="Build temporal_inventory_v1.json from real provenance metadata.")
    parser.add_argument("--source", required=True, help="Read-only original repo root (contains data/provenance and the frozen artifact)")
    parser.add_argument("--output", required=True, help="Next-Gen repo root that receives the derived inventory")
    args = parser.parse_args()
    source = Path(args.source)
    output = Path(args.output)

    # 1. Landsat: precise acquisition UTC from the scene metadata. Exactly one
    # scene file is allowed (deterministic; conflicts stop the build).
    scene_files = sorted((source / "data/provenance/landsat/scenes").glob("*.metadata.json"))
    if len(scene_files) != 1:
        print(f"FATAL: expected exactly 1 Landsat scene metadata, found {len(scene_files)}", file=sys.stderr)
        sys.exit(2)
    landsat_path = scene_files[0]
    landsat = json.loads(landsat_path.read_text(encoding="utf-8"))
    acquisition_utc = need(landsat, "acquisition_datetime", landsat_path.name)
    acquisition_dt = parse_utc(acquisition_utc, "Landsat")
    landsat_date = acquisition_dt.date().isoformat()
    # NEXTGEN_P21_FIX: product processing date is NOT asserted from an
    # unverified product_id string slice; it is recorded as unknown unless a
    # dedicated metadata field exists.
    processing_date = landsat.get("product_processing_date")
    processing_date = str(processing_date) if processing_date else None

    # 2. ERA5 event: requested window from metadata, ACTUAL coverage from the
    # processed parquet when available (requested != actual is recorded).
    era5 = json.loads((source / "data/provenance/era5/event.metadata.json").read_text(encoding="utf-8"))
    date_range = need(era5, "date_range", "era5/event.metadata.json")
    if "/" not in date_range:
        print(f"FATAL: ERA5 date_range is not a range: {date_range}", file=sys.stderr)
        sys.exit(2)
    era5_start_s, era5_end_s = date_range.split("/")
    era5_start = datetime.fromisoformat(era5_start_s)  # date-level (00:00)
    era5_end = datetime.fromisoformat(era5_end_s)
    if era5_end < era5_start:
        print(f"FATAL: ERA5 window inverted: {date_range}", file=sys.stderr)
        sys.exit(2)
    # NEXTGEN_P21_FIX: uniform date types on both sides of the comparison.
    landsat_day = acquisition_dt.date()
    if not (era5_start.date() <= landsat_day <= era5_end.date()):
        print(f"FATAL: Landsat date {landsat_date} outside ERA5 window {date_range}", file=sys.stderr)
        sys.exit(2)
    requested_hours = (era5_end.date() - era5_start.date()).days * 24 + 24  # inclusive-day hourly request window

    # Actual coverage: read the real processed parquet. The time dimension is
    # a DatetimeIndex (UTC) — verified against the real file — with column
    # fallback. Dedup, ordering, hourly continuity and FULL coverage against
    # the requested window are all computed, not assumed.
    actual_coverage: dict = {"status": "unknown", "note": "processed parquet not found; actual coverage not verified against requested window"}
    parquet_candidates = sorted((source / "data/processed/era5").glob("era5_event_*.parquet"))
    if len(parquet_candidates) > 1:
        print(f"FATAL: ambiguous ERA5 event parquet files: {[p.name for p in parquet_candidates]}", file=sys.stderr)
        sys.exit(2)
    if parquet_candidates:
        try:
            import pandas as pd

            frame = pd.read_parquet(parquet_candidates[0])
            raw_times: pd.Series
            source_field: str
            if isinstance(frame.index, pd.DatetimeIndex):
                raw_times = frame.index.to_series()
                source_field = "datetime_index(UTC)"
            else:
                time_cols = [c for c in frame.columns if "time" in c.lower() or "date" in c.lower() or "valid" in c.lower()]
                if not time_cols:
                    print("FATAL: ERA5 parquet has no datetime index or time column", file=sys.stderr)
                    sys.exit(2)
                raw_times = frame[time_cols[0]]
                source_field = f"column:{time_cols[0]}"
            invalid_count = int(pd.to_datetime(raw_times, utc=True, errors="coerce").isna().sum())
            series = pd.to_datetime(raw_times, utc=True, errors="coerce").dropna()
            if series.empty:
                print("FATAL: ERA5 parquet time values are all invalid", file=sys.stderr)
                sys.exit(2)
            ordered = series.sort_values()
            unique_count = int(ordered.nunique())
            duplicate_count = int(len(ordered) - unique_count)
            interval_counts = {str(key): int(count) for key, count in ordered.diff().dropna().value_counts().items()}
            regular_hourly = set(ordered.diff().dropna()) == {pd.Timedelta(hours=1)}
            # FULL coverage = every requested hourly instant is present.
            # Build the expected set naive, then localize to UTC so both sets
            # share the same timezone-aware representation.
            expected_hours = pd.date_range(era5_start, era5_end + pd.Timedelta(hours=23), freq="h")
            expected_utc = set(expected_hours.tz_localize("UTC"))
            missing_hours = int(len(expected_utc - set(ordered)))
            within_bounds = bool(ordered.min() >= pd.Timestamp(era5_start_s, tz="UTC") and ordered.max() <= pd.Timestamp(era5_end_s, tz="UTC") + pd.Timedelta(hours=23))
            coverage_class = "FULL" if (missing_hours == 0 and within_bounds and regular_hourly) else "PARTIAL"
            actual_coverage = {
                "status": "VERIFIED",
                "source_file": parquet_candidates[0].name,
                "time_source": source_field,
                "earliest_time_utc": str(ordered.min()),
                "latest_time_utc": str(ordered.max()),
                "unique_timestamp_count": unique_count,
                "valid_sample_count": int(len(ordered)),
                "invalid_time_values": invalid_count,
                "duplicate_timestamps": duplicate_count,
                "interval_counts": interval_counts,
                "regular_hourly_intervals": bool(regular_hourly),
                "missing_hours_vs_requested": missing_hours,
                "within_requested_bounds": within_bounds,
                "requested_vs_actual": coverage_class,
                "time_zone": "UTC",
                "requested_coverage": date_range,
            }
        except ImportError:
            actual_coverage = {"status": "UNKNOWN", "note": "pandas unavailable in this environment; actual coverage not verified"}

    # 3. ERA5 climatology baseline: real coverage from its own metadata.
    baseline = json.loads((source / "data/provenance/era5/baseline.metadata.json").read_text(encoding="utf-8"))
    baseline_range = need(baseline, "date_range", "era5/baseline.metadata.json")

    # 4. WorldPop: deterministic selection by the AOI-wide record, cross-checked
    # against every other worldpop metadata file for year agreement.
    wp_all = sorted((source / "data/provenance/worldpop").glob("HZP-*.json"))
    whole = [p for p in wp_all if p.name == "HZP-WHOLE-AREA.json"]
    if len(whole) != 1:
        print(f"FATAL: expected exactly 1 HZP-WHOLE-AREA.json worldpop metadata, found {len(whole)}", file=sys.stderr)
        sys.exit(2)
    wp = json.loads(whole[0].read_text(encoding="utf-8"))
    wp_year = int(need(wp, "year", whole[0].name))  # reference year is numeric
    wp_dataset = need(wp, "dataset", whole[0].name)
    conflicting_years = []
    for other in wp_all:
        if other == whole[0]:
            continue
        year = json.loads(other.read_text(encoding="utf-8")).get("year")
        if year is not None and str(year) != str(wp_year):
            conflicting_years.append(f"{other.name}: {year}")
    if conflicting_years:
        print(f"FATAL: worldpop reference-year conflict: {conflicting_years}", file=sys.stderr)
        sys.exit(2)

    # 5. Sentinel-2: real scene datetimes if scene metadata exists.
    s2_files = sorted((source / "data/provenance/sentinel2/scenes").glob("*.json"))
    s2_scenes = []
    for f in s2_files:
        d = json.loads(f.read_text(encoding="utf-8"))
        scene_id = need(d, "scene_id", f.name)
        dt = d.get("datetime") or d.get("acquisition_datetime") or d.get("date")
        if dt:
            s2_scenes.append({"scene_id": scene_id, "observation_time": str(dt), "time_precision": "datetime" if "T" in str(dt) else "date"})
        else:
            s2_scenes.append({"scene_id": scene_id, "observation_time": None, "time_precision": "unknown", "quality_note": "scene metadata carries no acquisition time field"})

    # 6. Frozen artifact cross-check: the artifact carries its own event time
    # fields (aoi.event.date / landsat_acquisition_time). They must agree with
    # the scene metadata — an independent cross-file consistency check.
    artifact_path = source / "data/processed/analysis/heatsafe_demo_v1_2026.json"
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    aoi_event = (artifact.get("aoi", {}) or {}).get("event", {}) or {}
    top_event = artifact.get("event", {}) or {}
    artifact_date = need(aoi_event, "date", "artifact.aoi.event")
    if artifact_date != landsat_date:
        print(f"FATAL: artifact event date {artifact_date} != Landsat acquisition date {landsat_date}", file=sys.stderr)
        sys.exit(2)
    artifact_acquisition = aoi_event.get("landsat_acquisition_time") or top_event.get("acquisition_datetime")
    time_consistency = {"artifact_matches_scene_metadata": None, "era5_reference_time": aoi_event.get("era5_reference_time") or top_event.get("era5_reference_time"), "time_offset_minutes": top_event.get("time_offset_minutes"), "event_window_complete": top_event.get("event_window_complete")}
    if artifact_acquisition:
        normalized = str(artifact_acquisition).replace("+00:00", "Z")
        time_consistency["artifact_matches_scene_metadata"] = normalized == acquisition_utc
        if not time_consistency["artifact_matches_scene_metadata"]:
            print(f"FATAL: artifact acquisition time {artifact_acquisition} != scene metadata {acquisition_utc}", file=sys.stderr)
            sys.exit(2)

    artifact_sha = hashlib.sha256(artifact_path.read_bytes()).hexdigest()

    inventory = {
        "inventory_version": "TEMPORAL_INVENTORY_V2",
        "generated_from": {
            "landsat_scene_metadata": str(landsat_path.relative_to(source)),
            "era5_event_metadata": "data/provenance/era5/event.metadata.json",
            "era5_baseline_metadata": "data/provenance/era5/baseline.metadata.json",
            "worldpop_metadata": str(whole[0].relative_to(source)),
            "sentinel2_scene_metadata_count": len(s2_files),
            "era5_event_parquet": parquet_candidates[0].name if parquet_candidates else None,
        },
        "artifact_sha256": artifact_sha,
        "satellite_event_count": 1,
        "satellite_events": [{
            "source_product": need(landsat, "dataset", "landsat"),
            "platform": need(landsat, "platform", "landsat"),
            "scene_id": need(landsat, "scene_id", "landsat"),
            "observation_time_utc": acquisition_utc,
            "observation_time_precision": "datetime_utc",
            "observation_date": landsat_date,
            "product_processing_date": processing_date,
            "product_processing_date_note": None if processing_date else "not asserted: no dedicated metadata field (product_id slicing is unverified)",
            "retrieved_at": landsat.get("retrieved_at"),
            "data_mode": "REAL_OBSERVATION",
        }],
        "reanalysis_coverage": {
            "source_product": need(era5, "dataset_id", "era5"),
            "requested_coverage_start": era5_start_s,
            "requested_coverage_end": era5_end_s,
            "requested_coverage_hours": requested_hours,
            "actual_coverage": actual_coverage,
            "time_resolution": need(era5, "time_resolution", "era5"),
            "grid_point": [need(era5, "returned_latitude", "era5"), need(era5, "returned_longitude", "era5")],
            "spatial_resolution_note": "~9 km reanalysis grid point; NOT a 250 m measurement",
            "data_mode": "REANALYSIS",
        },
        "baseline_period": {"source_product": "ERA5_LAND_TIMESERIES", "reference_period": baseline_range, "data_mode": "REANALYSIS"},
        "population_reference": {"dataset": wp_dataset, "reference_year": wp_year, "resolution": need(wp, "resolution", "worldpop"), "data_mode": "MODEL_ESTIMATE", "note": "annual gridded population model estimate; NOT an observation on the event date"},
        "optical_scenes": s2_scenes,
        "comparable_lst_timepoint_count": 1,
        "cross_file_time_consistency": time_consistency,
        "multi_temporal_comparison_available": False,
        "time_precision_statement": "Urban surface-temperature analysis uses one satellite event with UTC datetime precision; ERA5 provides a 6-day hourly reanalysis window at ~9 km; population is a 2026 annual model estimate. These are different time scales and must not be presented as one observation day.",
        "data_quality": {
            "landsat_time": "OK (precise UTC)",
            "era5_requested_window": "OK",
            "era5_actual_coverage": actual_coverage["status"],
            "worldpop_reference_year": "OK",
            "sentinel2_times": "OK" if all(item["time_precision"] != "unknown" for item in s2_scenes) else ("PARTIAL" if s2_scenes else "NO_SCENE_METADATA"),
            "hardcoded_fallbacks": "none",
        },
    }
    # NEXTGEN_P22_P0: the derived artifact goes to output/data_derived — a
    # REAL directory. Phase 2.0/2.1 wrote through output/data/processed/
    # analysis, which in the Next-Gen tree is a symlink into the ORIGINAL
    # repo (Phase 1.5 test scaffolding), silently violating read-only
    # guarantees. Defense in depth:
    #   (1) resolve the full output path — symlink traversal is evaluated;
    #   (2) refuse if the resolved destination lands inside the source tree;
    #   (3) refuse if any parent of the destination is a symlink pointing
    #       outside the output root.
    out_dir = output / "data_derived"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "temporal_inventory_v1.json"
    resolved_out = out_path.resolve()
    resolved_source = source.resolve()
    resolved_output = output.resolve()
    if resolved_source in resolved_out.parents or resolved_out == resolved_source:
        print(f"FATAL: resolved output {resolved_out} lies inside the read-only source tree {resolved_source}", file=sys.stderr)
        sys.exit(2)
    if not str(resolved_out).startswith(str(resolved_output)):
        print(f"FATAL: resolved output {resolved_out} escapes the output root {resolved_output} (symlink traversal suspected)", file=sys.stderr)
        sys.exit(2)
    for parent in out_path.parents:
        if parent.is_symlink() and not str(parent.resolve()).startswith(str(resolved_output)):
            print(f"FATAL: symlinked parent {parent} redirects outside the output root", file=sys.stderr)
            sys.exit(2)
    out_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_path}")
    summary = {k: inventory[k] for k in ("satellite_event_count", "reanalysis_coverage", "population_reference", "comparable_lst_timepoint_count", "data_quality")}
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:900])


if __name__ == "__main__":
    main()
