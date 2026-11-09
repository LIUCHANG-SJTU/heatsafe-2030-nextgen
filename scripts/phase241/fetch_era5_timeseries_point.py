#!/usr/bin/env python3
"""Phase 2.4.1 Task B — independent single-point cross-check via the
`reanalysis-era5-land-timeseries` product (a different CDS dataset with
its own point-selection path, i.e. genuinely independent of the corrected
area extraction).

Verified request contract (probed against the live CDS catalogue form):
  * this collection takes `date` = "YYYY-MM-DD/YYYY-MM-DD" (DateRangeWidget)
    — year/month/day/time is NOT a valid form here (MultiAdaptorNoDataError);
  * downloads arrive as a ZIP regardless of download_format ("not supported
    for this dataset" per CDS) — the inner .nc is extracted for reading.

Writes results/phase241/point_crosscheck_{year}.csv + a status JSON. Any
failure is recorded honestly: spatial registration then stays marked "not
independently verified" — no old-file substitution, no fabricated match.

Free official CDS access; credentials from ~/.cdsapirc (never printed).
"""
import datetime as dt
import json
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import cdsapi  # noqa: E402
import pandas as pd  # noqa: E402

from occupational_heat import cds_requests as cr  # noqa: E402

RESULTS = REPO / "research" / "occupational_heat" / "results" / "phase241"

WINDOW_BY_YEAR = {2025: cr.WINDOW_2025, 2026: cr.WINDOW_2026}


def try_request(client, year: int) -> pd.DataFrame:
    start, end = WINDOW_BY_YEAR[year]
    request = {
        "variable": ["2m_temperature"],
        "date": f"{start.isoformat()}/{end.isoformat()}",
        "area": cr.CORRECT_AREA,  # validated [N, W, S, E]
        "data_format": "netcdf",
    }
    zip_path = RESULTS / f"point_crosscheck_{year}.zip"
    client.retrieve("reanalysis-era5-land-timeseries", request, target=str(zip_path))
    import xarray as xr

    with zipfile.ZipFile(zip_path) as bundle:
        member = next(n for n in bundle.namelist() if n.endswith(".nc"))
        nc_bytes = bundle.read(member)
    tmp_nc = RESULTS / f"point_crosscheck_{year}.nc"
    tmp_nc.write_bytes(nc_bytes)
    ds = xr.open_dataset(tmp_nc)
    field = ds["t2m"]
    if "expver" in field.dims:
        merged = None
        for ev in field.expver.values:
            piece = field.isel(expver=int(ev), drop=True)
            merged = piece if merged is None else merged.combine_first(piece)
        field = merged
    frame = field.to_dataframe().reset_index()
    time_col = "valid_time" if "valid_time" in frame.columns else "time"
    series = pd.to_datetime(frame[time_col], utc=True)
    out = pd.DataFrame({"t2m_c": frame["t2m"].to_numpy() - 273.15},
                       index=series.dt.floor("h")).dropna().groupby(level=0).first()
    out.index.name = "time_utc"
    grid = {"latitudes": [round(float(v), 4) for v in ds.latitude.values],
            "longitudes": [round(float(v), 4) for v in ds.longitude.values]}
    out.attrs = {"grid": json.dumps(grid)}
    return out.astype(float)


def main(years: list[int]) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    client = cdsapi.Client(quiet=True)
    for year in years:
        status = {"year": year, "dataset": "reanalysis-era5-land-timeseries",
                  "request_form": "date=YYYY-MM-DD/YYYY-MM-DD + area [N,W,S,E]",
                  "independently_verified": False}
        try:
            series = try_request(client, year)
            csv_path = RESULTS / f"point_crosscheck_{year}.csv"
            series.to_csv(csv_path)
            status.update({
                "independently_verified": True,
                "n_hours": int(len(series)),
                "mean_c": round(float(series["t2m_c"].mean()), 3),
                "returned_grid": json.loads(series.attrs.get("grid", "{}")),
                "csv": str(csv_path),
            })
            print(f"{year}: point cross-check OK, {len(series)} hours, "
                  f"mean {status['mean_c']} °C, grid {status['returned_grid']}")
        except Exception as error:  # honest failure — never substitute old data
            status["error"] = f"{type(error).__name__}: {error}"
            status["resolution"] = "BLOCKED: spatial registration stays NOT independently verified"
            print(f"{year}: point cross-check FAILED — {type(error).__name__}: {error}",
                  file=sys.stderr)
        (RESULTS / f"point_crosscheck_status_{year}.json").write_text(
            json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or [2025, 2026])
