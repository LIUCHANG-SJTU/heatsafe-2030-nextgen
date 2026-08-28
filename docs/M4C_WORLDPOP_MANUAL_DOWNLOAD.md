# M4C WorldPop Manual Download

M4C uses 11 official WorldPop China 2026 constrained 100 m R2025A v1
GeoTIFFs. Download each file manually in a browser and place it in:

`data/manual/worldpop/m4c/`

Do not download `chn_agesex_structures_2026_CN_100m_R2025A_v1.zip`; that is
the approximately 49 GB full archive. Do not use `curl`, `wget`, Python,
Rasterio `/vsicurl/`, or GDAL remote access for these national rasters.

The official metadata confirms that `t` means both sexes. Age code semantics
are `00` = 0 to 12 months, `01` = 1 to 4 years, subsequent codes are five-year
groups, and `90` = 90 years and over.

| Purpose | Age code | Official filename | Official page/source | Approx. size | Local destination | Downloaded? | Validated? |
|---|---:|---|---|---:|---|---|---|
| Total population | n/a | [chn_pop_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_pop_2026_CN_100m_R2025A_v1.tif) | [WP00839 record](https://hub.worldpop.org/geodata/summary?id=72928) | 878.14 MB | `data/manual/worldpop/m4c/chn_pop_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 0-14 | 00 | [chn_t_00_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_00_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 871.17 MB | `data/manual/worldpop/m4c/chn_t_00_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 0-14 | 01 | [chn_t_01_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_01_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 875.76 MB | `data/manual/worldpop/m4c/chn_t_01_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 0-14 | 05 | [chn_t_05_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_05_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 876.59 MB | `data/manual/worldpop/m4c/chn_t_05_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 0-14 | 10 | [chn_t_10_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_10_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 876.80 MB | `data/manual/worldpop/m4c/chn_t_10_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 65+ | 65 | [chn_t_65_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_65_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 876.65 MB | `data/manual/worldpop/m4c/chn_t_65_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 65+ | 70 | [chn_t_70_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_70_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 876.65 MB | `data/manual/worldpop/m4c/chn_t_70_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 65+ | 75 | [chn_t_75_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_75_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 876.26 MB | `data/manual/worldpop/m4c/chn_t_75_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 65+ | 80 | [chn_t_80_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_80_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 875.42 MB | `data/manual/worldpop/m4c/chn_t_80_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 65+ | 85 | [chn_t_85_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_85_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 872.91 MB | `data/manual/worldpop/m4c/chn_t_85_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |
| Age 65+ | 90 | [chn_t_90_2026_CN_100m_R2025A_v1.tif](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/CHN/v1/100m/constrained/chn_t_90_2026_CN_100m_R2025A_v1.tif) | [WP00841 record](https://hub.worldpop.org/geodata/summary?id=80688) | 867.94 MB | `data/manual/worldpop/m4c/chn_t_90_2026_CN_100m_R2025A_v1.tif` | [ ] | [ ] |

The total expected download is approximately 9.62 GB using the sizes displayed
on the official WorldPop pages. Browser and filesystem size displays may differ
slightly because of decimal versus binary units; file-size matching is therefore
reported but not used as a lineage gate.

After all downloads finish, run the offline validator:

```bash
.venv/bin/python scripts/validate_m4c_worldpop_manual_files.py
```

M4C local raster processing is allowed only after the validator reports 11/11
files present, readable, metadata-valid, and covering the frozen demo AOI.
