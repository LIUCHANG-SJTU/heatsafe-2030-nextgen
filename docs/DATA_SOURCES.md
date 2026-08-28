# Data Sources and Acquisition Gates

M0 performs no external download. Each adapter fails explicitly until its M1 preflight is completed. Every automated real download must be spatially and temporally bounded, cached under `data/raw`, and accompanied by a sidecar metadata JSON.

| Adapter | Dataset / candidate ID | Intended role | Source | M1 gate |
|---|---|---|---|---|
| ERA5-Land | `reanalysis-era5-land-timeseries` | REAL shared temporal anomaly and persistence | Copernicus CDS / ECMWF | M3B implemented as one nearest 0.1-degree grid point with 1991-2020 climatology, a 2026 event window, cache, checksums, and provenance. It is not presented as 250 m air temperature. |
| Landsat ST | `landsat-c2-l2` | REAL intra-urban LST pattern | [USGS science source](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature), accessed through Microsoft Planetary Computer | M2 implemented with live STAC asset discovery, AOI QA screening, signed COG window reads, official scaling, cache, checksums and scene provenance. USGS is the dataset provider; Microsoft is the access service. |
| WorldPop API v2 | API response `worldpop_R2025A_2026_100m` | REAL estimated total, 0-14, and 65+ population | [WorldPop API](https://api.worldpop.org/v2/) | M1 implemented with raw response caching, request budget, and per-grid API provenance. The API response does not prove a Hub ID/version/DOI mapping. |
| WorldPop Hub raster | Hub `72928` / `80688`, R2025A v1, DOI `10.5258/SOTON/WP00839` / `10.5258/SOTON/WP00841` | M4C production raster backend | [Population record](https://hub.worldpop.org/geodata/summary?id=72928) / [age-sex record](https://hub.worldpop.org/geodata/summary?id=80688) | Manual browser ingest approved for 11 individual TIFF layers. The 49 GB age-sex archive is prohibited. Raster provenance remains separate from API provenance. |
| Sentinel-2 L2A | `sentinel-2-l2a` | REAL NDVI / vegetation-coverage proxy | ESA/Copernicus science data, accessed through Microsoft Planetary Computer | M3A implemented with B04/B08 physical reflectance, SCL QA, nearest-neighbor SCL alignment, dual water semantics, bounded COG windows, cache, checksums, and scene provenance. Sentinel-2 is not used for LST. |

## Sidecar contract

```json
{
  "dataset": "",
  "provider": "",
  "source_url": "",
  "retrieved_at": "",
  "time_range": "",
  "bbox": [],
  "license": "",
  "checksum": "sha256:...",
  "data_mode": "REAL",
  "notes": ""
}
```

Processed artifacts must retain source IDs and checksums that resolve back to raw files. Raw files are immutable; a changed upstream artifact receives a new cache key and sidecar.

## Large artifact acquisition policy

External files in the hundreds-of-megabytes or gigabytes range are never
downloaded automatically by project code, command-line download tools, GDAL,
or Rasterio remote access. A user downloads each approved asset from its
official page in a browser and places it in a dataset-specific `data/manual`
directory. The pipeline may then perform offline filename, lineage, metadata,
AOI coverage, small-window readability, file-size, and streaming-checksum
validation. National source rasters are processed in place; only bounded AOI
crops may be written under `data/raw`.

## M1 live result

The 2.5 km pilot contains 100 projected 250 m cells. WorldPop API v2 returned REAL estimated population for all cells. Grid totals differ from the whole-area query by 6.729%; both values are retained without scaling because API raster/polygon boundary behavior is not fully specified.

The 6.729% population conservation gap remains open technical debt. A future
WorldPop raster backend must cross-audit the API aggregation; M1 PASS does not
close that methodological issue.

## M2 Landsat semantics

M2 uses one QA-screened Landsat scene for real spatial surface temperature. It
does not provide temporal anomaly, heat duration, humidity, or air temperature.
Accordingly the surface-temperature component is REAL, Hazard remains MIXED, and
the complete risk analysis remains MIXED.

## M3A Sentinel-2 semantics

M3A uses REAL Level-2A B04/B08 observations and the SCL classification layer.
Official product metadata supplies the reflectance quantification and additive
offsets; NDVI is never calculated directly from unscaled DN. Water is a clear
observation for scene QA but is excluded from land NDVI. The primary capacity
proxy is the percentile rank of whole-grid vegetation fraction at the project
heuristic threshold `NDVI > 0.30`.

The observations are REAL, while `VEGETATION_PROXY_HEURISTIC` describes the
method. It is not a claim that overall Adaptive Capacity is scientifically or
policy validated. Hazard and the complete analysis remain MIXED until temporal
heat context is implemented.

## M3B ERA5-Land semantics

The requested pilot coordinate is retained alongside the coordinate returned
by CDS. ERA5-Land contributes one shared hourly context: historical same-hour
July percentile, hour-specific P90 persistence, and explanatory relative
humidity. It does not create spatial differences among the 100 cells.

When WorldPop, Landsat, Sentinel-2, and ERA5 modes are all explicitly REAL, the
API source-data mode becomes REAL. The model remains
`PRELIMINARY_HEURISTIC`. The WorldPop 6.729% conservation gap and pilot_v1
vegetation saturation remain open technical debt.
