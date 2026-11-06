# M6.11 Final Public Runtime Freeze and GitHub Release

## Status

`M6_11_STATUS = PASS`

The accepted Cloudflare competition runtime is frozen in the private GitHub repository `LIUCHANG-SJTU/heatsafe-2030-deploy` at commit `0e63f46aaaaafa1850a6a546d2f46794452eee54` and annotated tag `competition-deploy-v2`.

The public Worker was not modified or redeployed during M6.11.

## Public Runtime

| Field | Value |
| --- | --- |
| Public URL | <https://heatsafe-2030.cyrus-ai-lab.workers.dev> |
| Cloudflare version | `6debc47a-79eb-4b5a-8a64-08423d19b776` |
| Public runtime frozen | YES |
| Workers plan | FREE |
| Fixed monthly cost | USD 0 within Workers Free quotas |
| Public provider | NONE |
| Optional provider | `glm-5.3-flash` (disabled) |
| Model API called | NO |
| Database required | NO |
| Persistent storage required | NO |

## GitHub Release

| Field | Value |
| --- | --- |
| Repository | `LIUCHANG-SJTU/heatsafe-2030-deploy` |
| Visibility | PRIVATE |
| Default branch | `main` |
| GitHub identity | `LIUCHANG-SJTU` |
| Parent SHA | `c6856e43463f245e38b857470b0f3c6466a4c2cd` |
| Final release SHA | `0e63f46aaaaafa1850a6a546d2f46794452eee54` |
| Remote main SHA | `0e63f46aaaaafa1850a6a546d2f46794452eee54` |
| Remote SHA match | PASS |

`competition-deploy-v1` remains an unchanged lightweight tag (`git` object type `commit`) targeting `c6856e43463f245e38b857470b0f3c6466a4c2cd`.

`competition-deploy-v2` is an annotated tag (`git` object type `tag`). Its tag object is `f4a3aa903750655eead11369c9e63a52b8831770`, and it targets release commit `0e63f46aaaaafa1850a6a546d2f46794452eee54`.

Only branch `main` exists remotely. No history rewrite, amend, squash, or force push was used.

## Verification

| Gate | Result |
| --- | --- |
| Cloudflare runtime tests | 17/17 PASS |
| Python/TypeScript differential parity | 37/37 EXACT, 0 FAIL |
| Frontend tests | 32/32 PASS |
| TypeScript typecheck | PASS |
| Frontend production build | PASS |
| Copied release re-verification | PASS |
| Science hashes | PASS |
| Secret audit | PASS |
| Private credentials | 0 |
| Forbidden artifacts | 0 |

The copied release was independently installed, tested, typechecked, and built from `/home/liuchang/Projects/heatsafe-2030-deploy/cloudflare`. No deployment was performed from the copy.

## Science Freeze

| Artifact | SHA-256 |
| --- | --- |
| Science JSON | `85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da` |
| Science GeoJSON | `7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec` |

The frozen dataset contains 400 grids: 315 analyzable land grids and 85 water-excluded grids.

## Release Contents

The v2 source release contains the accepted TypeScript Worker, React frontend, frozen runtime data, fixtures, tests, Wrangler configuration, release manifest, and reproducibility documentation under `cloudflare/`.

The runtime includes the MapLibre GL JS 6.9.0 production correction: the module worker and `maplibre-gl-shared.mjs` are bundled as Worker Static Assets. It uses no external map provider and no paid Cloudflare binding.

## Readiness

- `READY_FOR_SUBMISSION_PACKAGING = YES`
- `READY_FOR_VIDEO_PRODUCTION = YES`
- `PUBLIC_DEPLOYMENT_MODIFIED = NO`
