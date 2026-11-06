# M6.9.1 Wrangler local gate

Wrangler 4.38.0 installed locally and served the Worker and Static Assets at `http://127.0.0.1:8787`. The frozen Docker repository was not changed. The Cloudflare project changed only its package version declaration and generated npm lockfile/dependencies; no TS Worker semantics changed. No deployment, provider call, or remote resource was created.

The first install attempt used the official npm registry but `^4.38.0` resolved to Wrangler 4.133.0, which requires Workers Types 5.x. Wrangler 4.38.0 declares the project's existing Workers Types 4.x peer range, so the version was pinned. The sandbox restricted network interface inspection and home-directory logs; the local runtime was started with approved host execution and `WRANGLER_LOG_PATH=/tmp/heatsafe-m691-wrangler-logs`. No TLS verification or registry safety setting was disabled.

Wrangler returned 200 for `/`, JS/CSS, `/health`, `/api/v1/demo`, 400-grid collection and Top-1 detail, both Actions endpoints, Agent status/query, and valid Agent SSE. SPA fallback returned HTML; unknown `/api/v1/nonexistent` returned JSON 404. Provider status is disabled, and the eight tool names are exposed. Frontend tests pass 32/32 and Worker TypeScript typecheck passes. Both frozen artifact hashes match. A static scan of Worker source, bundle, frontend assets, data and fixtures found no provider key, private key or GLM endpoint.

**Deployment readiness remains NO.** Actual behavior diverges from the frozen Python provider=None oracle:

| Behavior | Python | Wrangler TS |
| --- | --- | --- |
| Increased greenery, quantified risk reduction | `SCOPE_LIMITATION` | Demo summary fallback |
| High exposure + good green | `query_grids`, four matches, map highlight | Demo summary, no grid results or map action |
| Selected-grid actions | 37 Evidence facts, supporting refs, guidance and map selection | 29 Evidence facts; card refs and guidance empty, no map action |
| Methodology risk-scope refusal | Evidence IDs assigned | Returned Evidence has no IDs |
| Invalid grid SSE | Error event from stream | HTTP 404 JSON |

The TS source currently stamps `validation.status=PASS` without running a port of the Python validator. The 9 stored Python tool fixtures are oracle snapshots; the M6.9 tests did not actually assert them against TS tool output. Therefore the earlier M6.9 report's `9 fixtures: 7 exact / 2 equivalent / 0 failed`, Evidence/validator/Action parity claims, and absence of blocker are not established. These findings are existing M6.9 implementation gaps, not Wrangler incompatibility. They require a separately authorized parity correction; this gate-closure stage did not change Agent behavior.

Observed loopback wall times, one sample each: Demo 2.3 ms, grids 9.4 ms, grid 2.2 ms, hotspot actions 4.1 ms, SSE 4.0 ms. These are neither CPU timings nor evidence of meeting Cloudflare Free's 10 ms CPU limit. Compare/query paths were not separately profiled, and query is not reachable from the TS fallback route used in the smoke.

`WRANGLER_LOCAL_RUNTIME = PASS`; `PYTHON_TS_PARITY = FAIL`; `READY_FOR_FREE_CLOUDFLARE_DEPLOY = NO_PARITY_GATES_FAIL`; `CLOUDFLARE_10MS_CPU_ACCEPTANCE = NOT_PROVEN_LOCALLY`; `PUBLIC_DEPLOYMENT_EXECUTED = NO`.
