# Reflectance Scaling

The sampled live product metadata reports:

- `BOA_QUANTIFICATION_VALUE = 10000`
- B04 `BOA_ADD_OFFSET = -1000`
- B08 `BOA_ADD_OFFSET = -1000`
- nodata DN = `0`
- saturated DN = `65535`

The verified conversion is performed before NDVI:

```text
B04_reflectance = B04_DN * 0.0001 + (-0.1)
B08_reflectance = B08_DN * 0.0001 + (-0.1)
```

The additive offset does not cancel in a raw-DN NDVI ratio. STAC exposes no
conflicting scale/offset; it is recorded as `NOT_EXPOSED_BY_STAC`.
