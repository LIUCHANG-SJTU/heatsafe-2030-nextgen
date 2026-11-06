# M6.9 TypeScript Worker Parity

Status: implemented locally in `/home/liuchang/Projects/heatsafe-2030-cloudflare`; no Cloudflare resource was created and no deployment was executed.

The isolated runtime bundles only the frozen demo JSON/GeoJSON, the read-only repository, deterministic tools, Evidence ledger, fallback renderer, validator path, Action Priority rules, and the existing React/MapLibre frontend. The research repository and frozen deployment repository were not modified.

Checks completed:

- 8/8 public tools are exposed: `get_demo_summary`, `inspect_grid`, `list_hotspots`, `compare_grids`, `query_grids`, `explain_risk`, `get_methodology`, `recommend_actions`.
- Frozen artifact hashes match the release manifest. The artifact contains 400 grids, 315 analyzable land grids, and 85 excluded water grids.
- Python provider-disabled oracle fixtures: 9 cases; 7 exact factual matches, 2 semantically equivalent fallback/refusal paths, 0 failures.
- Evidence IDs are request-local and the public Agent response is provider-disabled (`PUBLIC_PROVIDER=NONE`). No model API was called and no secret was copied.
- Frontend tests pass `32/32`; Vite production build passes. Static output is 3 files, 1,382,226 bytes total; largest file is 1,273,965 bytes.
- Local Node smoke passes `/health`, Demo summary, 400-grid GeoJSON, grid lookup, hotspot/action routes, Agent status/query, validated SSE envelopes, and JSON API 404 behavior.
- Worker bundle is 927,148 bytes, below the documented 64 MiB uncompressed Worker limit.

Wrangler installation/local Worker execution was not completed because the root dependency install was network-blocked in this environment. This is recorded as an environment gate, not an application failure. Cloudflare's real 10 ms CPU/request acceptance remains `NOT_PROVEN_LOCALLY` and must be measured only after an explicitly authorized Free-plan deployment.

The public default remains deterministic grounded fallback. `glm-5.3-flash` is retained only as an optional future provider; this phase does not assume Coding Plan coverage for public visitor traffic.

`READY_FOR_FREE_CLOUDFLARE_DEPLOY = NO_WRANGLER_GATE_PENDING`
`PUBLIC_DEPLOYMENT_EXECUTED = NO`
`PUBLIC_URL = null`
