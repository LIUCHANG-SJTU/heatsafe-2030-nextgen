#!/usr/bin/env python3
"""Phase 2.2 Task A — fetch ERA5-Land hourly 2t/dewpoint for the 2025
calendar window (2025-07-27..2025-08-01) around the GHCNh XIAOSHAN station,
for observation-vs-reanalysis cross-validation. Free official CDS access;
credentials from ~/.cdsapirc (never printed). One year earlier than the
frozen 2026 event window — used because the GHCNh public archive does not
yet include 2026.

Usage: python fetch_era5_2025_window.py
"""
import cdsapi  # noqa: F401  (installed in the project venv)

TARGET = "/home/liuchang/Projects/heatsafe-2030-nextgen/research/occupational_heat/data/external/era5_2025/era5_land_2025_window.nc"


def main() -> None:
    client = cdsapi.Client(quiet=True)
    client.retrieve(
        "reanalysis-era5-land",
        {
            "variable": ["2m_temperature", "2m_dewpoint_temperature"],
            "year": "2025",
            "month": ["07", "08"],
            "day": [f"{d:02d}" for d in range(27, 32)] + ["01"],
            "time": [f"{h:02d}:00" for h in range(24)],
            "area": [30.30, 120.35, 30.15, 120.50],  # box around XIAOSHAN 30.228N 120.432E
            "data_format": "netcdf",
            "download_format": "unarchived",
        },
        target=TARGET,
    )
    print("DOWNLOAD_COMPLETE")


if __name__ == "__main__":
    main()
