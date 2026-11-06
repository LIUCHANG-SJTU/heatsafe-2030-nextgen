# AOI Strategy

## pilot_v1

`pilot_v1` is the fixed 2.5 km by 2.5 km engineering validation AOI centered near
120.093 E, 30.211 N. Its 100 cells are constructed as exact 250 m squares in
derived UTM `EPSG:32651`, then transformed to WGS84 for external APIs.

It is retained unchanged across M1 and M2 for regression and provenance. It does
not represent Hangzhou as a whole and its low estimated population makes it a
poor default competition narrative.

## demo_aoi

`demo_aoi` is reserved for a future, separately provenance-tracked, higher-density
Hangzhou presentation area. It has not been selected or created. It must not
overwrite `pilot_v1` or its artifacts.

