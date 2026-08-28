# M5A Frontend Integration

## Scope

Turn the approved Stitch export in `design/stitch-final/` into a single React/Vite application. The backend remains the source of truth through `/api/v1/demo`, `/api/v1/demo/grids`, and `/api/v1/demo/grids/{grid_id}`. No M4C data or methods are recomputed in the browser.

## Architecture

- `src/api`: typed fetch client and API response contracts
- `src/hooks`: TanStack Query cache for summary, grid collection, and selected detail
- `src/components`: layout, KPI, MapLibre map, selected-grid detail, hotspots, decomposition, and provenance sections
- `src/lib`: formatting and thematic property/color mapping
- Vite proxy maps `/api` to the local FastAPI service

## Verification

Build with `npm run build`, run unit tests with `npm test`, then run FastAPI and Vite together for a browser smoke test at desktop and mobile widths. The map uses one GeoJSON source and expressions for all nine thematic layers; water cells remain visible but render risk as N/A.

## Boundary

M5A does not add an agent, scenario simulator, authentication, persistence, or new scientific processing. Those belong to a later phase after this API/UI contract is stable.
