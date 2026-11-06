# M6.11.6 Pages Front Door Performance Optimization

## Status

`M6_11_6_STATUS = PASS`

The production URL remains <https://heatsafe-2030.pages.dev>. Only the Pages project was redeployed. The frozen Worker, Agent, science, and GitHub `competition-deploy-v2` release were not modified.

## Root Cause

The previous Pages deployment contained no frontend files and used this catch-all routing contract:

```json
{"version":1,"include":["/*"],"exclude":[]}
```

Consequently, the document, JS, CSS, favicon, MapLibre worker, and shared module all invoked the Pages Function and `HEATSAFE` Service Binding before the frozen Worker returned them.

The accepted CSS also imported Google Fonts. Three cold-cache before runs generated nine font-related requests. Two font files failed with `ERR_CONNECTION_CLOSED`; successful font files took up to 3.143 seconds.

## Optimized Architecture

```text
/, SPA routes, /assets/*, MapLibre modules
  -> Pages static assets

/health, /api/*
  -> Pages Function
  -> HEATSAFE Service Binding
  -> frozen heatsafe-2030 Worker
```

The deployed `_routes.json` now invokes Functions only for `/health` and `/api/*`.

The Pages project contains the accepted frontend build. `index.html`, main JS, the MapLibre worker, and `maplibre-gl-shared.mjs` exactly match the frozen build hashes. The only intentional Pages-only difference is the CSS font stack: the measured Google Fonts import was removed and replaced with system sans-serif and monospace stacks. The frozen frontend source was not changed.

## Routing Proof

With the local Service Binding target deliberately absent:

| Request | Result |
| --- | --- |
| `/` | 200 static HTML |
| main JS | 200 static JavaScript |
| MapLibre worker | 200 static JavaScript |
| `/health` | 503 because the dynamic service was absent |

After the frozen local Worker was connected, `/health`, `/api/*`, Agent, Action, and SSE returned normally. SPA fallback remained static and unknown `/api/*` remained a JSON 404.

Therefore:

- Static Function matches before: all static requests
- Static Function matches after: 0
- Dynamic Function routes after: `/health`, `/api/*`

## Performance

Measurements used the same Google Chrome 150 headless setup, no proxy environment, disabled browser cache, three successful cold-cache runs, and the same usable-UI condition.

| Metric, median | Before | After | Improvement |
| --- | ---: | ---: | ---: |
| Document response | 530.3 ms | 474.6 ms | 10.5% |
| DOMContentLoaded | 1,607.8 ms | 1,157.1 ms | 28.0% |
| Load event | 1,609.7 ms | 1,157.2 ms | 28.1% |
| First usable UI | 4,060.7 ms | 2,920.1 ms | 28.1% |
| Main JS request | 1,040.8 ms | 570.9 ms | 45.2% |
| CSS request | 459.0 ms | 429.4 ms | 6.4% |

External font requests fell from nine across the three before runs to zero after optimization. Observed font failures fell from two to zero, and browser external runtime origins fell from Google Fonts/Google Fonts Static to none.

Standalone no-proxy curl samples did not show an improvement for the MapLibre module files: the worker median TTFB changed from 0.802 s to 0.947 s and the shared module from 0.788 s to 1.017 s. No MapLibre-specific speedup is claimed from that noisy network sample. The complete browser UI nevertheless reached usable state faster and MapLibre acceptance passed.

## Regression Gates

| Gate | Result |
| --- | --- |
| Worker tests | 17/17 PASS |
| Python/TypeScript parity | 37/37 EXACT |
| Frontend tests | 32/32 PASS |
| Pages tests/typecheck/build | PASS |
| Public core comparison | 33/33 EXACT |
| Approved CSS difference | System fonts only |
| Agent | 19/19 EXACT |
| Actions | 2/2 EXACT |
| SSE | 3/3 EXACT |
| React | PASS |
| MapLibre | PASS |
| Browser exceptions | 0 |
| Browser failed requests | 0 |
| Browser requests to `workers.dev` | 0 |
| Public secret exposure | NONE |

Direct Pages delivery uses `application/javascript` while Worker Static Assets used `text/javascript`; both are valid JavaScript MIME types and the JS/module bytes are unchanged.

## Freeze and Cost

| Field | Value |
| --- | --- |
| Worker version | `6debc47a-79eb-4b5a-8a64-08423d19b776` |
| Worker modified/redeployed | NO / NO |
| `competition-deploy-v2` modified | NO |
| Service Binding | `HEATSAFE -> heatsafe-2030` |
| Pages secrets | 0 |
| Paid bindings | 0 |
| Workers plan | FREE |
| Fixed monthly cost | USD 0 |
| Mainland direct access | USER_ALREADY_CONFIRMED_PASS |

Static requests now bypass Pages Functions. Only `/health` and `/api/*` consume the shared Workers Free dynamic quota. This remains zero fixed cost within the Free quota and is not unlimited free usage.
