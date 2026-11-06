# Landsat Scene Selection Method

M2 searches Microsoft Planetary Computer collection `landsat-c2-l2` for Landsat
8/9 scenes intersecting `pilot_v1`, from 2026-06-01 through the configured latest
available date, with scene cloud cover at most 50 percent.

Scene metadata cloud cover is only a coarse prefilter. For every candidate with
Surface Temperature and QA_PIXEL assets, the pipeline reads only the pilot AOI
window of QA_PIXEL and calculates AOI-valid coverage. It excludes QA bits 0-5:
fill, dilated cloud, cirrus, cloud, cloud shadow and snow. Water is retained
(`water_mask_policy=KEEP`). The chosen scene maximizes AOI-valid fraction; newer
acquisition time and then lower scene cloud cover break ties.

The project coverage thresholds are:

- HIGH: at least 0.80
- MEDIUM: at least 0.50 and below 0.80
- LOW: at least 0.20 and below 0.50
- INSUFFICIENT: below 0.20

These are project quality-control thresholds, not USGS standards. An
INSUFFICIENT grid does not publish LST statistics and cannot enter hazard
normalization.

The COG is stored on a 30 m raster grid, while the ST asset reports 100 m GSD for
the thermal measurement. Both values are retained in provenance; the stored
30 m spacing is not described as native thermal resolution. Product pixels are
aggregated to the 250 m HeatSafe grid using a
pixel-center polygon mask after CRS transformation. The output is not described
as native 250 m Landsat data. Median LST is the primary spatial indicator and P90
describes the hot tail; maximum LST is audit-only.

The dataset provider is USGS. Microsoft Planetary Computer is only the STAC/COG
access service. Signed URLs are ephemeral and are not used as stable provenance.
