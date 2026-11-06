# Sentinel-2 STAC Contract

Accessed: 2026-08-25T05:46:20.823273+00:00

- STAC API: `https://planetarycomputer.microsoft.com/api/stac/v1`
- Collection: `sentinel-2-l2a`
- Initial window: `2026-07-21/2026-08-10`
- Candidate items: `12`
- B04 asset key: `B04`
- B08 asset key: `B08`
- SCL asset key: `SCL`
- Product metadata asset key: `product-metadata`
- Item projection code: `EPSG:32651`
- Asset projection metadata: `{"b04": {"epsg": "EPSG:32651", "gsd": 10.0, "nodata": null, "offset": null, "raster_bands": null, "scale": null, "shape": [10980, 10980], "transform": [10.0, 0.0, 199980.0, 0.0, -10.0, 3400020.0]}, "b08": {"epsg": "EPSG:32651", "gsd": 10.0, "nodata": null, "offset": null, "raster_bands": null, "scale": null, "shape": [10980, 10980], "transform": [10.0, 0.0, 199980.0, 0.0, -10.0, 3400020.0]}, "scl": {"epsg": "EPSG:32651", "gsd": 20.0, "nodata": null, "offset": null, "raster_bands": null, "scale": null, "shape": [5490, 5490], "transform": [20.0, 0.0, 199980.0, 0.0, -20.0, 3400020.0]}}`

Item and collection STAC do not expose reflectance `raster:bands` scale/offset
for B04/B08. Scaling is therefore read from each official `MTD_MSIL2A.xml`
product metadata artifact, never inferred from DN values.

ESA/Copernicus is the science provider. Microsoft Planetary Computer is the
access service.
