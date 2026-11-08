#!/usr/bin/env python3
"""Phase 2.3.1 Experiment 2 — ERA5-Land 2026 frozen window at the AIRPORT box
(XIAOSHAN), independent from the frozen AOI-side grid point. Same free CDS
access; credentials from ~/.cdsapirc (never printed)."""
import cdsapi

TARGET = "/home/liuchang/Projects/heatsafe-2030-nextgen/research/occupational_heat/data/external/era5_2025/era5_land_2026_airport.nc"

client = cdsapi.Client(quiet=True)
client.retrieve(
    "reanalysis-era5-land",
    {
        "variable": ["2m_temperature"],
        "year": "2026",
        "month": ["07", "08"],
        "day": [f"{d:02d}" for d in list(range(27, 32)) + [1]],
        "time": [f"{h:02d}:00" for h in range(24)],
        "area": [30.30, 120.50, 30.15, 120.35],  # XIAOSHAN airport box
        "data_format": "netcdf",
        "download_format": "unarchived",
    },
    target=TARGET,
)
print("DOWNLOAD_COMPLETE")
