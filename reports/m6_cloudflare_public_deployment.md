# M6.10 Cloudflare Free Public Deployment

## Result

`M6_10_STATUS = PASS`

HeatSafe 2030 is publicly available at:

<https://heatsafe-2030.cyrus-ai-lab.workers.dev>

The final deployed Worker version is `6debc47a-79eb-4b5a-8a64-08423d19b776`. Wrangler reported a 1 ms startup time and a Worker upload of 950.29 KiB (113.44 KiB gzip).

## Free-Only Deployment

- Cloudflare account: `384442803@qq.com's Account` (`495ce21c5a8d1bf1cec54c861251377b`)
- Workers plan: Free, manually verified in the Dashboard (`350 / 100,000` requests shown with an Upgrade control)
- Worker: `heatsafe-2030`
- Hostname: free `workers.dev` subdomain
- Paid bindings: 0
- D1, KV, R2, Durable Objects, Queues, Hyperdrive, Vectorize, Containers and Workers AI: not configured
- Custom domain: not configured
- Database and persistent storage: not required
- Public provider: `NONE`
- Optional disabled provider: `glm-5.3-flash`
- Model API calls: none
- Required fixed monthly cost: USD 0 within Workers Free account-wide quotas; usage is not unlimited

The 100,000 dynamic-request daily quota is shared by the Cloudflare account, not allocated separately to HeatSafe.

## Acceptance

- Local Worker/parity tests: 17/17 pass
- Frozen Python to TypeScript parity: 37/37 exact, 0 fail
- Frontend tests: 32/32 pass
- TypeScript and production build: pass
- Public homepage, health, Demo API and SPA fallback: pass
- Public grids: 400 total, 315 analyzable land, 85 water-excluded
- Public tools: 8/8
- Public Agent oracle: 19/19 exact
- Public Action API oracle: 2/2 exact
- Public SSE oracle: 3/3 exact, including canonical invalid-grid error event
- Unknown API route: JSON 404
- Browser acceptance: React, MapLibre, selected-grid interaction, Action UI and Agent SSE interaction pass
- Browser runtime exceptions and critical failed requests: 0
- External map sources: 0; MapLibre renders bundled frozen GeoJSON
- Public secret exposure: none

During browser acceptance, the first deployment exposed a production-only static packaging issue: MapLibre 6.9.0 requested its module worker through SPA fallback and received HTML. The build now emits both the official MapLibre worker and its required `maplibre-gl-shared.mjs` dependency as same-origin JavaScript assets. A regression test verifies both assets, their relative dependency contract, and non-empty output. The corrected public version was redeployed and the full acceptance suite was repeated.

## Science Integrity

- JSON SHA-256: `85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da`
- GeoJSON SHA-256: `7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec`
- Status: pass; no scientific recomputation or risk-model change

## Free CPU Gate

Cloudflare Analytics GraphQL `workersInvocationsAdaptive` was queried after representative public health, Demo, grid, Action, Agent, constrained-query and SSE requests. The GraphQL schema descriptions independently confirmed that CPU and wall-time quantiles are expressed in microseconds.

| Metric | Observed |
|---|---:|
| Window | 2026-09-17 08:17:38 to 10:17:38 UTC |
| Requests | 121 |
| Successful | 121 |
| Errors | 0 |
| CPU P50 | 690 us (0.690 ms) |
| CPU P99 | 4,773 us (4.773 ms) |
| CPU maximum | 5,882 us (5.882 ms) |
| Free CPU limit | 10,000 us (10 ms) |

`CLOUDFLARE_FREE_CPU_ACCEPTANCE = PASS`

All observed invocations were successful, the maximum observed CPU time remained below the Free 10 ms per-invocation budget, and no exceeded-CPU/resource failures appeared in the measured window. Paid tracing or observability was not enabled.

## Readiness

- `READY_FOR_PUBLIC_DEMO = YES`
- `READY_FOR_VIDEO_RECORDING = YES`
- `READY_FOR_COMPETITION_URL = YES`
