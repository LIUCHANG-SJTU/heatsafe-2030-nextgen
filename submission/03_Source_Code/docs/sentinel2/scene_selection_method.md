# Sentinel-2 Scene Selection Method

M3A uses Sentinel-2 Level-2A surface reflectance from ESA/Copernicus, accessed
through Microsoft Planetary Computer. The fixed `pilot_v1` engineering AOI is
used without relocation or enlargement.

## Search and selection

The initial search window is 2026-07-21 through 2026-08-10, centered on the
2026-07-31 Landsat acquisition. A single scene is preferred when at least 80%
of pilot analysis pixels are clear observations. Candidates are ordered by:

1. HIGH project QC class;
2. pilot observation-valid fraction, descending;
3. absolute time difference from the Landsat scene, ascending;
4. scene-level cloud cover, ascending.

If no initial scene is HIGH, the search expands to 2026-07-01 through
2026-08-30. A QA-screened temporal median composite is required only if the
expanded window still has no HIGH single scene. The live M3A run found a HIGH
scene in the initial window, so no composite was constructed.

These HIGH/MEDIUM/LOW/INSUFFICIENT thresholds are HeatSafe quality-control
heuristics, not ESA quality classes.

## Reflectance and alignment

B04 and B08 are converted from DN to physical surface reflectance using scale
and additive offsets from the signed product `MTD_MSIL2A.xml` metadata. NDVI is
computed only after conversion. B04, B08, and SCL are aligned to a fixed 10 m
analysis raster. SCL is categorical and is resampled only with nearest-neighbor.

## Separate masks and water semantics

The observation-quality mask excludes SCL no-data, saturated/defective, cloud
shadow, medium/high-probability cloud, thin cirrus, and snow/ice classes. Water
is retained as a clear observation for scene selection.

The vegetation analysis mask additionally excludes water. Therefore water is
not assigned an NDVI vegetation value and is not part of the clear-land
denominator. It remains non-green in the whole-grid denominator:

```text
green_fraction_grid = green pixels / clear observed pixels
green_fraction_land = green pixels / clear land pixels
```

`green_fraction_grid` is the primary adaptive-capacity proxy. The land-only
fraction is diagnostic and must not be interpreted as whole-grid vegetation.
The formal `NDVI > 0.30` green threshold is a HeatSafe project heuristic.
