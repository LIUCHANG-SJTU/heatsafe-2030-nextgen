# M4C WorldPop Manual Files

This directory is the local ingest boundary for the 11 WorldPop national
GeoTIFF layers required by M4C. Download the files manually in a web browser
and place them directly in this directory. Do not rename them.

Lineage:

- Population: China, 2026, constrained 100 m, R2025A v1,
  DOI `10.5258/SOTON/WP00839`.
- Age/sex: China, 2026, constrained 100 m, R2025A v1, both sexes (`t`),
  DOI `10.5258/SOTON/WP00841`.

The required filenames and official download links are listed in
`docs/M4C_WORLDPOP_MANUAL_DOWNLOAD.md`. Do not download the approximately
49 GB complete age/sex archive. Only the 11 individual TIFF files are needed.

After placing files here, run:

```bash
.venv/bin/python scripts/validate_m4c_worldpop_manual_files.py
```

The validator is offline. It reads metadata and a small Hangzhou AOI window,
then computes each file's SHA256 by streaming the file. It does not copy the
national rasters or load their full arrays into memory.

All raster files in this directory are ignored by Git. This README is the only
file in the directory intended for source control.
