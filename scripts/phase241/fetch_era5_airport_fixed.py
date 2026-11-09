#!/usr/bin/env python3
"""Phase 2.4.1 P0-A/A2/A3 — corrected ERA5-Land airport-box downloads.

Fixes applied vs scripts/phase22/fetch_era5_2026_airport.py:
  1. area=[N, W, S, E] with West < East (the 2026 request had them swapped,
     which produced the anomalous 3599-longitude ring);
  2. NO month×day cartesian product: July 27–31 and August 1 are two
     explicit requests merged on UTC (12 phantom dates → exactly 6 days);
  3. every merged file passes programmatic acceptance (era5_qc) BEFORE use;
  4. old NetCDFs are never overwritten — new files live in
     data/external/era5_241/ with download time, request params, SHA-256.

Free official CDS access; credentials from ~/.cdsapirc (never printed).
Run:  python scripts/phase241/fetch_era5_airport_fixed.py 2025 2026
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import cdsapi  # noqa: E402

from occupational_heat import cds_requests as cr  # noqa: E402
from occupational_heat import era5_qc  # noqa: E402

OUT_DIR = REPO / "research" / "occupational_heat" / "data" / "external" / "era5_241"
RAW_DIR = OUT_DIR / "raw"
VARIABLES = ["2m_temperature"]
UTC = dt.timezone.utc

WINDOW_BY_YEAR = {2025: cr.WINDOW_2025, 2026: cr.WINDOW_2026}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def merge_pieces(pieces: list[Path], merged_target: Path) -> None:
    import xarray as xr

    merged = None
    for piece in pieces:
        ds = xr.open_dataset(piece)
        merged = ds if merged is None else xr.concat([merged, ds], dim="valid_time" if "valid_time" in ds.dims else "time")
    merged = merged.sortby("valid_time" if "valid_time" in merged.dims else "time")
    merged.to_netcdf(merged_target)


def fetch_year(client, year: int, log: list[dict]) -> Path:
    start, end = WINDOW_BY_YEAR[year]
    requests = cr.build_year_requests((start, end))  # validates the box + splits months
    window_start = dt.datetime(year, start.month, start.day, tzinfo=UTC)
    window_end = dt.datetime(
        end.year, end.month, end.day, 23, tzinfo=UTC
    )
    pieces: list[Path] = []
    for fragment in requests:
        request = {
            "variable": VARIABLES,
            "year": str(fragment["year"]),
            "month": f"{fragment['month']:02d}",
            "day": [f"{d:02d}" for d in fragment["days"]],
            "time": [f"{h:02d}:00" for h in range(24)],
            "area": cr.CORRECT_AREA,  # [N, W, S, E] — validated in build_year_requests
            "data_format": "netcdf",
            "download_format": "unarchived",
        }
        raw_path = RAW_DIR / f"era5_land_{year}_m{fragment['month']:02d}.nc"
        if not raw_path.exists():  # idempotent re-runs keep already-fetched months
            client.retrieve("reanalysis-era5-land", request, target=str(raw_path))
        log.append({
            "year": year, "month": fragment["month"], "days": fragment["days"],
            "request": request, "raw_file": str(raw_path),
            "raw_sha256": sha256(raw_path), "downloaded_at": dt.datetime.now(UTC).isoformat(),
        })
        pieces.append(raw_path)

    merged_target = OUT_DIR / f"era5_land_{year}_airport_fixed.nc"
    if not merged_target.exists():
        merge_pieces(pieces, merged_target)

    validated_area = cr.validate_area(cr.CORRECT_AREA, expect=cr.EXPECTED_BOX_CENTER)
    qc = era5_qc.validate_downloaded_netcdf(merged_target, validated_area, window_start, window_end)
    if not qc["passed"]:  # defensive: validate_* raises on failure already
        raise RuntimeError(f"{merged_target.name} failed acceptance QC")
    audit = era5_qc.audit_grid_points(merged_target, cr.STATION)
    return merged_target


def main(years: list[int]) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results_dir = REPO / "research" / "occupational_heat" / "results" / "phase241"
    results_dir.mkdir(parents=True, exist_ok=True)
    client = cdsapi.Client(quiet=True)
    log: list[dict] = []
    for year in years:
        merged = fetch_year(client, year, log)
        audit = era5_qc.audit_grid_points(merged, cr.STATION)
        (results_dir / f"era5_spatial_audit_{year}.json").write_text(
            json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
        nearest = audit["nearest_valid_cell"]
        print(f"{year}: nearest VALID cell {nearest['lat']}N/{nearest['lon_normalized']}E "
              f"at {nearest['distance_km']} km ({nearest['valid_hours']} valid hours); "
              f"{audit['n_all_nan_cells']} all-NaN cells excluded")
    (OUT_DIR / "download_log.json").write_text(
        json.dumps({"requests": log, "area_contract": "CDS [North, West, South, East]",
                    "corrected_area": cr.CORRECT_AREA}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("DOWNLOAD_AND_QC_COMPLETE")


if __name__ == "__main__":
    years = [int(a) for a in sys.argv[1:]] or [2025, 2026]
    main(years)
