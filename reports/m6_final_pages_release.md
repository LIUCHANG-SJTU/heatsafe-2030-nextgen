# M6.11.7 Final Pages Front Door Release Freeze

## Status

`M6_11_7_STATUS = PASS`

The source corresponding to the final competition entry is frozen in the private repository `LIUCHANG-SJTU/heatsafe-2030-deploy` at commit `6d4b36a1174a9f22d03c1b988c1b99341ecf9fb0` and annotated tag `competition-deploy-v3`.

No Pages or Worker deployment was performed during M6.11.7.

## Public Runtime

| Field | Value |
| --- | --- |
| Primary competition URL | <https://heatsafe-2030.pages.dev> |
| Backup engineering URL | <https://heatsafe-2030.cyrus-ai-lab.workers.dev> |
| Pages deployment ID | `04ecbd0e-f358-4bbb-82c7-3228e05af1b0` |
| Frozen Worker version | `6debc47a-79eb-4b5a-8a64-08423d19b776` |
| Mainland direct access | PASS |
| Fixed monthly cost | USD 0 within Cloudflare Free quotas |

Pages serves `/`, SPA routes, and `/assets/*` directly as static assets. Only `/health` and `/api/*` enter the Pages Function and call `HEATSAFE -> heatsafe-2030` through the Service Binding.

## GitHub Release

| Field | Value |
| --- | --- |
| Repository | `LIUCHANG-SJTU/heatsafe-2030-deploy` |
| Visibility | PRIVATE |
| Default branch | `main` |
| GitHub identity | `LIUCHANG-SJTU` |
| Parent SHA | `0e63f46aaaaafa1850a6a546d2f46794452eee54` |
| Final v3 release SHA | `6d4b36a1174a9f22d03c1b988c1b99341ecf9fb0` |
| Remote main SHA | `6d4b36a1174a9f22d03c1b988c1b99341ecf9fb0` |
| Remote SHA match | PASS |

`competition-deploy-v2` remains an unchanged annotated tag. Its tag object is `f4a3aa903750655eead11369c9e63a52b8831770`, targeting `0e63f46aaaaafa1850a6a546d2f46794452eee54`.

`competition-deploy-v3` is an annotated tag. Its tag object is `ddd06b17dfa5b5d749a85e0f8c7780e045282e88`, targeting `6d4b36a1174a9f22d03c1b988c1b99341ecf9fb0`.

`competition-deploy-v1` remains unchanged at `c6856e43463f245e38b857470b0f3c6466a4c2cd`. Only the `main` branch exists remotely. No force push or history rewrite was used.

## Reproducibility

The `pages-frontdoor/` subtree contains only the Pages Function, scripts, tests, route and Wrangler configuration, lockfile, and documentation. Generated frontend assets are intentionally excluded and are reproduced from `cloudflare/frontend/dist`.

| Gate | Result |
| --- | --- |
| Cloudflare frontend production build | PASS |
| Pages Function tests | 4/4 PASS |
| Pages TypeScript typecheck | PASS |
| Static preparation from repository layout | PASS |
| Routes (`/health`, `/api/*`) | EXACT |
| Service Binding (`HEATSAFE -> heatsafe-2030`) | EXACT |
| MapLibre module worker | PRESENT |
| `maplibre-gl-shared.mjs` | PRESENT |
| Google Fonts in generated Pages assets | 0 |

The static preparation and public comparison scripts support both the original standalone workspace and the deployment repository layout. No deployment command was run during verification.

## Audit

| Gate | Result |
| --- | --- |
| Secret audit | PASS |
| Private credentials | 0 |
| Staged `.env` files | 0 |
| Tracked `node_modules` | 0 |
| Tracked `.wrangler` state | 0 |
| Forbidden artifacts | 0 |

## Performance

First usable UI improved from 4060.7 ms to 2920.1 ms, a measured improvement of 28.1%. The final Pages copy contains no Google Fonts request.

## Readiness

- `PUBLIC_DEPLOYMENT_MODIFIED = NO`
- `READY_FOR_SUBMISSION_PREFLIGHT = YES`
