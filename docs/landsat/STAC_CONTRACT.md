# Landsat STAC Contract

Accessed: 2026-08-25T05:42:10.945355+00:00

- STAC API: `https://planetarycomputer.microsoft.com/api/stac/v1`
- Collection: `landsat-c2-l2`
- Search: bbox + datetime + `eo:cloud_cover <= 50`
- Confirmed Surface Temperature asset: `lwir11`
- Confirmed QA_PIXEL asset: `qa_pixel`
- Confirmed ST_QA asset: `qa`
- Confirmed item fields: `id`, `properties.datetime`, `properties.platform`,
  `properties.eo:cloud_cover`, `properties.landsat:scene_id`,
  `properties.proj:epsg`, assets and raster band metadata.

Science provider is USGS. Microsoft Planetary Computer is the access service.
Asset keys and scale metadata are discovered from live STAC, not assumed.
