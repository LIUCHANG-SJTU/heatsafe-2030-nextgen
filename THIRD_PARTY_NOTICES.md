# Third-Party Notices

HeatSafe 2030 source code is released under the [MIT License](LICENSE). Open Earth-observation datasets and third-party software retain their respective upstream licenses below.

## Open Scientific & Environmental Datasets

| Dataset | Provider | License / Terms |
| :--- | :--- | :--- |
| **Landsat 9** (Collection 2 Surface Temperature) | U.S. Geological Survey (USGS) | Public Domain |
| **Sentinel-2** (Level-2A Surface Reflectance / SCL) | European Space Agency / Copernicus | Copernicus Open Access License |
| **WorldPop 2026** (Constrained 100 m Population & Age Structure) | WorldPop, University of Southampton | CC-BY 4.0 (`10.5258/SOTON/WP00839`, `WP00841`) |
| **ERA5-Land** (Hourly Reanalysis) | ECMWF / Copernicus Climate Data Store | Copernicus License |
| **GHCNh** (Hourly Surface Station Records) | NOAA National Centers for Environmental Information | Public Domain |
| **Open-Meteo** (Optional Live Point Reference) | Open-Meteo | CC-BY 4.0 / Open API terms |

## Policy & Health Guidance References

- World Health Organization Regional Office for Europe — *Heat-health action plans: guidance, second edition* (2026).
- UN-Habitat / World Bank / UNEP — *Handbook on Urban Heat Management in the Global South* (2025).

## Key Software Dependencies

| Package | License |
| :--- | :--- |
| `react`, `react-dom` | MIT |
| `maplibre-gl` | BSD-3-Clause |
| `@tanstack/react-query` | MIT |
| `lucide-react` | ISC |
| `vite`, `typescript`, `vitest` | MIT / Apache-2.0 |
| `wrangler`, `@cloudflare/workers-types` | MIT / Apache-2.0 |
| `fastapi`, `pydantic`, `uvicorn`, `httpx` | MIT / BSD-3-Clause |

Full transitive dependency metadata is pinned in `frontend/package-lock.json`, `deployment/cloudflare-worker/package-lock.json`, and `backend/pyproject.toml`.
