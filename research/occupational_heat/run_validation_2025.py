#!/usr/bin/env python3
"""Phase 2.2 Task B — run the real observation-vs-reanalysis validation for
the 2025 calendar window (2025-07-27/2025-08-01 UTC), GHCNh XIAOSHAN vs
ERA5-Land nearest grid point, plus Task C shift-window proxies from the
STATION observations.

Outputs (research/occupational_heat/results/):
  validation_2025.json   — metrics + pairing diagnostics + provenance
  work_windows_2025.csv  — hypothetical shift-window exposure proxies
  run_manifest.json      — inputs/config/scope

SCOPE: RESEARCH_ONLY. Environmental proxies; no health-risk/WBGT claims.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parent
sys.path.insert(0, str(RESEARCH.parent))  # parent of the package dir

import pandas as pd  # noqa: E402

from occupational_heat import provenance  # noqa: E402
from occupational_heat.io_era5 import read_era5_netcdf  # noqa: E402
from occupational_heat.io_ghcnh import read_ghcnh, summarize  # noqa: E402
from occupational_heat.validate import metrics, pair_hourly  # noqa: E402
from occupational_heat.work_windows import pairwise_contrast, window_exposure  # noqa: E402

DATA = RESEARCH / "data" / "external"
RESULTS = RESEARCH / "results"
WINDOW_START, WINDOW_END = "2025-07-27", "2025-08-01"
STATION_CSV = DATA / "noaa_ghcnh" / "58457099999_2025.csv"
ERA5_NC = DATA / "era5_2025" / "era5_land_2025_window.nc"


def main() -> None:
    records = read_ghcnh(STATION_CSV)
    station_summary = summarize(records)
    station_series = pd.Series(
        {pd.Timestamp(r.hour_utc, tz="UTC"): r.air_temp_c for r in records},
    ).dropna()
    station_window = station_series[(station_series.index >= pd.Timestamp(f"{WINDOW_START}T00:00Z")) & (station_series.index <= pd.Timestamp(f"{WINDOW_END}T23:00Z"))]

    era5 = read_era5_netcdf(ERA5_NC)
    era5_window = era5.loc[station_window.index.min():station_window.index.max(), "t2m_c"]

    pairing = pair_hourly(station_window, era5_window)
    result = metrics(pairing.pairs, pairing.n_eff)
    RESULTS.mkdir(parents=True, exist_ok=True)
    pairing.pairs.to_csv(RESULTS / "validation_2025_pairs.csv")

    windows_table = window_exposure(station_window)
    windows_table.to_csv(RESULTS / "work_windows_2025.csv", index=False)
    contrast = pairwise_contrast(windows_table, "standard_0800_1200", "early_0600_1000")
    contrast_afternoon = pairwise_contrast(windows_table, "standard_0800_1200", "afternoon_1300_1700")

    report = {
        "study": "Observation-constrained outdoor working-hour heat exposure proxy (2025 calendar window)",
        "window_utc": [f"{WINDOW_START}T00", f"{WINDOW_END}T23"],
        "station": {
            "source": "NOAA GHCNh (open data, S3 noaa-global-hourly-pds)",
            "station_id": "58457099999",
            "name": "XIAOSHAN, CH",
            "latitude": 30.228333,
            "longitude": 120.431667,
            "note": "Xiaoshan airport station, ~26 km ENE of the HeatSafe AOI; represents the airport environment, not the AOI",
            "summary": station_summary,
        },
        "reanalysis": {
            "source": "CDS reanalysis-era5-land (2025 request)",
            "nearest_grid_point": era5.attrs.get("nearest_grid_point"),
            "note": "~9 km grid point; representative-error sources: coastal/urban gradient, elevation, airport siting",
        },
        "pairing": {"lag1_autocorr": pairing.lag1_autocorr, "coverage_class": pairing.coverage_class},
        "validation_metrics": result,
        "work_windows": json.loads(windows_table.to_json(orient="records")),
        "window_contrasts": {"standard_vs_early": contrast, "standard_vs_afternoon": contrast_afternoon},
        "scope": provenance.SCOPE_MARKERS,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "validation_2025.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    provenance.write_manifest(RESULTS, {"inputs": {
        "ghcnh_2025_csv_sha256": provenance.sha256(STATION_CSV),
        "era5_2025_nc_sha256": provenance.sha256(ERA5_NC),
    }, "config": {"window_utc": [WINDOW_START, WINDOW_END], "pairing": "inner join on UTC hour", "shift_windows": "hypothetical scenarios"}})
    print(json.dumps({"metrics": result, "windows": json.loads(windows_table.to_json(orient="records")), "contrasts": report["window_contrasts"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
