# LICENSE_AUDIT — code and data licensing

> Audited 2026-12-26 from installed `node_modules` package metadata (frontend) and public upstream licenses (backend framework + data sources).

## Frontend dependencies (all permissive, no copyleft)

| Package | Version | License |
|---|---|---|
| react / react-dom | 18.3.1 | MIT |
| @tanstack/react-query | 5.102.8 | MIT |
| maplibre-gl | 4.7.1 | BSD-3-Clause |
| lucide-react | 0.468.0 | ISC |
| vite / vitest / jsdom | 6.4.3 / 2.1.9 / 25.0.1 | MIT |
| @vitejs/plugin-react | 4.7.0 | MIT |
| typescript | 5.9.3 | Apache-2.0 |
| @testing-library/{react,jest-dom,user-event} | latest | MIT |
| @types/* | — | MIT |

No GPL/AGPL/LGPL, no network-copyleft (AGPL) runtime dependency in the shipped frontend bundle. `maplibre-gl` (BSD-3) is the map renderer — forked from MapLibre open source, no Mapbox account or paid tier required.

## Backend / infrastructure

- FastAPI + Uvicorn + Pydantic + xarray/pandas/numpy stack — permissive (MIT/BSD/Apache family).
- Deployment: Cloudflare Pages Static Assets + one Pages Function + Service Binding to a Worker; all within Cloudflare Free tier. No paid APIs, no model-provider keys committed, no paid services added for the competition.

## Data licenses (public sources)

| Data | License / terms |
|---|---|
| GHCNh station observations (NOAA NCEI) | U.S. Government work — public domain |
| ERA5-Land (Copernicus CDS) | Copernicus License — free, attribution required ("Contains modified Copernicus data") |
| Landsat 9 (USGS) | public domain |
| Sentinel-2 (Copernicus) | free/open — Copernicus terms |
| WorldPop 2026 | CC-BY 4.0 (attribution) |
| OSM raster tiles (basemap attempts) | ODbL — offline demo falls back to vector graticule instead of shipping tiles |

## Repository hygiene

- Secrets scan before push: no `.env`, no API keys, no tokens in tracked files (verified during the earlier GitHub backup of the full history).
- The GitHub repo is private by default; if made public for judging, the same audit applies — no credentials in history, `competition/forgehacks-2026/` contains documentation and screenshots only.

**Conclusion:** dependency and data licensing clear for public judging; attribution obligations are satisfied in the product's Data & Methodology section (source cards naming Landsat 9, Sentinel-2, WorldPop 2026, ERA5-Land).
