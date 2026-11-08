#!/usr/bin/env python3
"""Phase 2.3 Task C — the REAL 2026 external validation.

GHCNh CHI0000ZSHC (XIAOSHAN airport, official new product) vs the frozen
ERA5-Land 2026 window (144 hourly UTC timestamps, verified Phase 2.1).
Matching schemes A/B/C are all reported; B was fixed as the standard before
running. Outputs land in results/phase23/ — the Phase 2.2 2025 results are
left untouched as the historical baseline.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parent
sys.path.insert(0, str(RESEARCH.parent))

import pandas as pd  # noqa: E402

from occupational_heat import provenance  # noqa: E402
from occupational_heat.io_era5 import read_era5_parquet  # noqa: E402
from occupational_heat.io_ghcnh_v2 import hourly_series, read_ghcnh_parquet  # noqa: E402
from occupational_heat.validate import metrics, pair_hourly  # noqa: E402
from occupational_heat.work_windows import pairwise_contrast, window_exposure  # noqa: E402

GH_FILE = RESEARCH / "data" / "external" / "ghcnh_2026" / "GHCNh_CHI0000ZSHC_2026.parquet"
ERA5_FILE = Path("/home/liuchang/Projects/heatsafe-2030/data/processed/era5/era5_event_2026.parquet")
RESULTS = RESEARCH / "results" / "phase23"
WINDOW_START, WINDOW_END = "2026-07-27T00:00Z", "2026-08-01T23:00Z"


def main() -> None:
    gh = read_ghcnh_parquet(GH_FILE)
    era5 = read_era5_parquet(ERA5_FILE)["air_temperature_c"]
    era5_window = era5.loc[WINDOW_START:WINDOW_END]

    schemes: dict = {}
    for scheme in ("A", "B", "C"):
        series, diag = hourly_series(gh, scheme=scheme)
        series_window = series.loc[WINDOW_START:WINDOW_END]
        pairing = pair_hourly(series_window, era5_window)
        result = metrics(pairing.pairs, pairing.n_eff)
        result.update({"diagnostics": diag, "max_time_offset_min_reported": diag.get("max_offset_min")})
        schemes[scheme] = {"metrics": result, "pairing": {"lag1_autocorr": pairing.lag1_autocorr}}
        if scheme == "B":
            RESULTS.mkdir(parents=True, exist_ok=True)
            pairing.pairs.to_csv(RESULTS / "validation_2026_pairs_schemeB.csv")
            standard_series = series_window
            standard_pairs = pairing

    # Task D: shift-window proxies on REAL 2026 station observations (scheme B)
    windows_table = window_exposure(standard_series)
    windows_table.to_csv(RESULTS / "work_windows_2026.csv", index=False)
    contrasts = {
        "standard_vs_early": pairwise_contrast(windows_table, "standard_0800_1200", "early_0600_1000"),
        "standard_vs_afternoon": pairwise_contrast(windows_table, "standard_0800_1200", "afternoon_1300_1700"),
    }

    # complete-date pairing robustness (Task D): only local dates where all
    # four windows have data
    local = standard_series.tz_convert("Asia/Shanghai")
    complete_days = []
    for day, group in local.groupby(local.index.date):
        hours = set(group.index.hour)
        if {6, 7, 8, 9, 13, 14, 15, 16}.issubset(hours):
            complete_days.append(str(day))
            complete_days.append(float(group[(group.index.hour >= 6) & (group.index.hour < 10)].mean()))
            complete_days.append(float(group[(group.index.hour >= 13) & (group.index.hour < 17)].mean()))
    day_table = []
    for i in range(0, len(complete_days), 3):
        day_table.append({"local_date": complete_days[i], "early_mean_c": complete_days[i + 1], "afternoon_mean_c": complete_days[i + 2]})

    report = {
        "study": "REAL 2026 external validation: GHCNh XIAOSHAN vs frozen ERA5-Land window",
        "window_utc": [WINDOW_START, WINDOW_END],
        "station": {
            "product": "NOAA GHCNh (official; S3 noaa-ghcnh-pds, by-year parquet)",
            "ghcn_id": "CHI0000ZSHC",
            "name": "XIAOSHAN (airport)",
            "latitude": 30.2283,
            "longitude": 120.4317,
            "note": "same physical station as legacy ISD 58457099999; ISD is discontinued (last update 2025-08-24)",
        },
        "matching_schemes": schemes,
        "standard_scheme": "B (closest report within ±30 min of the hour; fixed before running)",
        "work_windows": json.loads(windows_table.to_json(orient="records")),
        "window_contrasts": contrasts,
        "complete_date_pairs": day_table,
        "scope": provenance.SCOPE_MARKERS,
    }
    (RESULTS / "validation_2026.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    provenance.write_manifest(RESULTS, {"inputs": {
        "ghcnh_2026_parquet_sha256": provenance.sha256(GH_FILE),
        "era5_frozen_parquet_sha256": provenance.sha256(ERA5_FILE),
    }, "config": {"window_utc": [WINDOW_START, WINDOW_END], "standard_scheme": "B"}})
    for scheme, payload in schemes.items():
        m = payload["metrics"]
        print(f"scheme {scheme}: n={m['n_pairs']} MAE={m.get('mae_c')} RMSE={m.get('rmse_c')} MBE={m.get('mean_bias_error_c')} r={m.get('pearson_r')}")
    print(json.dumps({"windows": json.loads(windows_table.to_json(orient="records")), "contrasts": contrasts}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
