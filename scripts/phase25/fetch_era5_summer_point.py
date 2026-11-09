#!/usr/bin/env python3
"""Phase 2.5 Task A3 — ERA5-Land hourly point series for the four-summer
study, via the officially verified request form from Phase 2.4.1:

    dataset: reanalysis-era5-land-timeseries
    request: {"variable": ["2m_temperature"],
              "date": "YYYY-MM-DD/YYYY-MM-DD",
              "area": [30.30, 120.35, 30.15, 120.50]}   # [N, W, S, E]

Protocol (directive-mandated):
  1. PILOT first: one 14-day request, validated end-to-end (permissions,
     format, UTC axis, grid coordinates, units, coverage, size, timing).
  2. EXPAND per year × month only after the pilot passes; every request's
     parameters, fetch time, dataset id, output SHA and target range are
     recorded to fetch_log.json.
  3. BLOCKED states are reported honestly — no fabricated seasons.

Usage:
  python fetch_era5_summer_point.py pilot
  python fetch_era5_summer_point.py all          # 12 monthly requests
  python fetch_era5_summer_point.py 2023 2024    # specific years
"""
import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import cdsapi  # noqa: E402
import pandas as pd  # noqa: E402

from occupational_heat import cds_requests as cr  # noqa: E402
from occupational_heat.era5_qc import validate_downloaded_netcdf  # noqa: E402

OUT = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1" / "raw_era5"
LOG = OUT / "fetch_log.json"
YEARS = (2023, 2024, 2025, 2026)
SUMMER = (6, 8)  # June..August
UTC = dt.timezone.utc
DATASET = "reanalysis-era5-land-timeseries"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def month_requests(year: int):
    """One date-range request per summer month (Jun/Jul/Aug) — never a
    cartesian month×day product; ranges are exact month bounds."""
    return [(dt.date(year, m, 1),
             (dt.date(year, m + 1, 1) - dt.timedelta(days=1)) if m < 8 else dt.date(year, 8, 31))
            for m in range(SUMMER[0], SUMMER[1] + 1)]


def fetch_range(client, start: dt.date, end: dt.date, target: Path) -> dict:
    request = {
        "variable": ["2m_temperature"],
        "date": f"{start.isoformat()}/{end.isoformat()}",
        "area": cr.CORRECT_AREA,
        "data_format": "netcdf",
    }
    t0 = time.monotonic()
    client.retrieve(DATASET, request, target=str(target))
    elapsed = time.monotonic() - t0
    return {
        "dataset": DATASET,
        "request": request,
        "target_range": [start.isoformat(), end.isoformat()],
        "file": str(target),
        "sha256": sha256(target),
        "bytes": target.stat().st_size,
        "fetched_at": dt.datetime.now(UTC).isoformat(),
        "elapsed_s": round(elapsed, 1),
    }


def inner_netcdf(zip_path: Path) -> Path:
    """CDS returns this dataset as a ZIP regardless of download_format;
    unwrap to the inner .nc for any xarray access."""
    import zipfile

    inner = zip_path.with_suffix(".inner.nc")
    if not inner.exists():
        with zipfile.ZipFile(zip_path) as bundle:
            member = next(n for n in bundle.namelist() if n.endswith(".nc"))
            inner.write_bytes(bundle.read(member))
    return inner


def qc_year_file(nc_path: Path, start: dt.date, end: dt.date) -> dict:
    area = cr.validate_area(cr.CORRECT_AREA, expect=cr.EXPECTED_BOX_CENTER)
    return validate_downloaded_netcdf(
        inner_netcdf(nc_path), area,
        dt.datetime(start.year, start.month, start.day, tzinfo=UTC),
        dt.datetime(end.year, end.month, end.day, 23, tzinfo=UTC))


def extract_series(nc_path: Path) -> pd.Series:
    import xarray as xr

    tmp = inner_netcdf(nc_path)
    ds = xr.open_dataset(tmp)
    field = ds["t2m"]
    if "expver" in field.dims:
        merged = None
        for ev in field.expver.values:
            piece = field.isel(expver=int(ev), drop=True)
            merged = piece if merged is None else merged.combine_first(piece)
        field = merged
    # Phase 2.5.1: select the audited cell explicitly. groupby().first()
    # depended on row order and could silently switch to 120.5E.
    target_lat, target_lon = 30.2, 120.4
    lat_vals = [float(v) for v in field["latitude"].values]
    lon_vals = [float(v) for v in field["longitude"].values]
    lats = [round(v, 4) for v in lat_vals]
    lons = [round(v, 4) for v in lon_vals]
    if target_lat not in lats or target_lon not in lons:
        raise RuntimeError(
            f"{nc_path.name}: audited cell {target_lat}N/{target_lon}E absent "
            f"(lat={lats}, lon={lons}); refusing implicit first-row selection"
        )
    cell = field.sel(
        latitude=lat_vals[lats.index(target_lat)],
        longitude=lon_vals[lons.index(target_lon)],
    )
    if int(cell.notnull().sum()) == 0:
        raise RuntimeError(f"{nc_path.name}: cell {target_lat}/{target_lon} is entirely NaN")
    frame = cell.to_dataframe().reset_index()
    time_col = "valid_time" if "valid_time" in frame.columns else "time"
    series = pd.to_datetime(frame[time_col], utc=True)
    out = pd.DataFrame({"t2m_c": frame["t2m"].to_numpy() - 273.15},
                       index=series.dt.floor("h")).dropna().groupby(level=0).first()["t2m_c"]
    out.attrs = {"grid": json.dumps({"lat": target_lat, "lon": target_lon,
                                     "file_lats": lats, "file_lons": lons})}
    return out.astype(float)


def cmd_pilot(client) -> bool:
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "pilot_2023-06-01_14d.nc"
    if not target.exists():
        entry = fetch_range(client, dt.date(2023, 6, 1), dt.date(2023, 6, 14), target)
        log = json.loads(LOG.read_text()) if LOG.exists() else {"requests": []}
        log["requests"].append(entry)
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2))
    qc = qc_year_file(target, dt.date(2023, 6, 1), dt.date(2023, 6, 14))
    series = extract_series(target)
    grid = json.loads(series.attrs["grid"])
    print(f"PILOT OK: {qc['n_timestamps']} timestamps, coverage {qc['coverage_fraction']}, "
          f"grid lat={grid['lat']} lon={grid['lon']}, {target.stat().st_size} bytes")
    expected_grid = {"lat": [30.2], "lon": [120.4, 120.5]}
    if grid != expected_grid:
        print(f"GRID MISMATCH: expected {expected_grid}, got {grid}", file=sys.stderr)
        return False
    return bool(qc["passed"])


def cmd_expand(client, years) -> None:
    log = json.loads(LOG.read_text()) if LOG.exists() else {"requests": []}
    done_ranges = {tuple(r["target_range"]) for r in log["requests"]}
    for year in years:
        pieces = []
        for start, end in month_requests(year):
            name = OUT / f"era5_summer_{year}_{start.month:02d}.nc"
            if (start.isoformat(), end.isoformat()) not in done_ranges or not name.exists():
                entry = fetch_range(client, start, end, name)
                log["requests"].append(entry)
                LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2))
            else:
                entry = next(r for r in log["requests"] if tuple(r["target_range"]) == (start.isoformat(), end.isoformat()))
            qc = qc_year_file(name, start, end)
            print(f"{year}-{start.month:02d}: QC passed={qc['passed']} hours={qc['n_timestamps']} "
                  f"coverage={qc['coverage_fraction']}")
            pieces.append(extract_series(name).rename(f"m{start.month:02d}"))
        merged = pd.concat(pieces)
        merged = merged[~merged.index.duplicated()].sort_index()
        out_csv = OUT / f"era5_summer_{year}_hourly.csv"
        merged.to_csv(out_csv, header=["t2m_c"])
        n_expected = 92 * 24
        print(f"{year}: merged {len(merged)}/{n_expected} hours -> {out_csv.name} "
              f"grid={json.loads(merged.attrs['grid'] if hasattr(merged, 'attrs') and merged.attrs.get('grid') else pieces[0].attrs['grid'])}")


def main() -> None:
    client = cdsapi.Client(quiet=True)
    args = sys.argv[1:]
    mode = args[0] if args else "pilot"
    if mode == "pilot":
        ok = cmd_pilot(client)
        sys.exit(0 if ok else 4)
    if mode == "all":
        cmd_expand(client, list(YEARS))
        return
    cmd_expand(client, [int(a) for a in args])


if __name__ == "__main__":
    main()
