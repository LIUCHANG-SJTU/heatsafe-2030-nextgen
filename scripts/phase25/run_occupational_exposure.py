#!/usr/bin/env python3
"""Phase 2.5 Task F — occupational heat-exposure window analysis on the
frozen seasonal_v1 STATION observations (ground truth only; ERA5-derived
quantities are labelled as reanalysis estimates, never as measured).

Windows (Beijing time, same as Phases 2.2-2.3.1):
  early    06:00-10:00   standard 08:00-12:00
  afternoon 13:00-17:00  late      15:00-19:00
A local date contributes to a window contrast only when ALL four hours
of both windows are present (paired completeness, no partial mixing).

Reported per year × window: mean °C, peak °C, ≥32 h, ≥35 h; same-date
paired contrasts (early−standard, afternoon−standard); extreme-hot days
(any window hourly ≥35); interannual comparison. NO heat-stress index is
computed (WBGT requires wet-bulb/globe inputs we do not have); dew-point
quality is audited but no index is derived from it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import pandas as pd  # noqa: E402

DATASET = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1"
RESULTS = REPO / "research" / "occupational_heat" / "results" / "phase25"
YEARS = (2023, 2024, 2025, 2026)
LOCAL_TZ = "Asia/Shanghai"
WINDOWS = {"early": (6, 7, 8, 9), "standard": (8, 9, 10, 11),
           "afternoon": (13, 14, 15, 16), "late": (15, 16, 17, 18)}
CONTRASTS = (("early", "standard"), ("afternoon", "standard"))


def local_frame(year: int) -> pd.DataFrame:
    frame = pd.read_csv(DATASET / f"pairs_{year}.csv")
    times = pd.to_datetime(frame["era5_valid_time_utc"], utc=True)
    frame = frame.assign(local_time=times.dt.tz_convert(LOCAL_TZ))
    frame["local_date"] = frame["local_time"].dt.date.astype(str)
    frame["local_hour"] = frame["local_time"].dt.hour
    return frame


def window_stats(sub: pd.DataFrame, hours: tuple) -> dict:
    sel = sub[sub["local_hour"].isin(hours)]
    complete = (sel.groupby("local_date").size() == len(hours))
    good_days = complete[complete].index
    full = sel[sel["local_date"].isin(good_days)]
    return {
        "n_complete_days": int(len(good_days)),
        "mean_c": round(float(full["station_temperature_c"].mean()), 2) if len(full) else None,
        "peak_c": round(float(full["station_temperature_c"].max()), 2) if len(full) else None,
        "hours_ge32": int((full["station_temperature_c"] >= 32).sum()),
        "hours_ge35": int((full["station_temperature_c"] >= 35).sum()),
    }


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = {"windows_bjt": {k: list(v) for k, v in WINDOWS.items()},
           "truth_source": "station observations (GHCNh); no reanalysis values enter these statistics",
           "heat_index_note": "no WBGT/heat index computed — required wet-bulb/globe inputs unavailable; dew point QC audited separately",
           "years": {}}
    contrast_rows = []
    for year in YEARS:
        frame = local_frame(year)
        year_out = {}
        for name, hours in WINDOWS.items():
            year_out[name] = window_stats(frame, hours)
        # same-date paired contrasts on fully complete days
        for a, b in CONTRASTS:
            ha, hb = WINDOWS[a], WINDOWS[b]
            sa = frame[frame["local_hour"].isin(ha)].groupby("local_date")["station_temperature_c"].mean()
            sb = frame[frame["local_hour"].isin(hb)].groupby("local_date")["station_temperature_c"].mean()
            ca = frame[frame["local_hour"].isin(ha)].groupby("local_date").size() == len(ha)
            cb = frame[frame["local_hour"].isin(hb)].groupby("local_date").size() == len(hb)
            common = ca[ca & cb].index.intersection(sa.index).intersection(sb.index)
            diff = (sa[common] - sb[common])
            entry = {
                "n_paired_days": int(len(common)),
                f"{a}_minus_{b}_mean_c": round(float(diff.mean()), 2) if len(common) else None,
                f"{a}_minus_{b}_median_c": round(float(diff.median()), 2) if len(common) else None,
                f"{a}_direction_consistent_days": int((diff > 0).sum() if "afternoon" in a else (diff < 0).sum()),
            }
            year_out[f"contrast_{a}_vs_{b}"] = entry
            if len(common):
                contrast_rows.append({"year": year, "contrast": f"{a}-{b}",
                                      "mean_c": entry[f"{a}_minus_{b}_mean_c"],
                                      "n_days": len(common)})
        extreme = frame[frame["station_temperature_c"] >= 35]
        year_out["extreme_hot_days_station_ge35"] = int(extreme["local_date"].nunique())
        year_out["dewpoint_audit"] = {
            "note": "dew_point_temperature not part of seasonal_v1 contract; exposure uses temperature only",
        }
        out["years"][str(year)] = year_out
        print(year, json.dumps({k: v for k, v in year_out.items() if k.startswith(("early", "standard", "afternoon", "late", "extreme", "contrast"))}, ensure_ascii=False)[:400])
    pd.DataFrame(contrast_rows).to_csv(RESULTS / "work_window_contrasts.csv", index=False)
    (RESULTS / "occupational_exposure_windows.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved occupational_exposure_windows.json")


if __name__ == "__main__":
    main()
