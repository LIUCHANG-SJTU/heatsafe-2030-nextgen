# M6.11.5 Minimal Pages Front Door

## Status

`M6_11_5_STATUS = PASS`

The minimal Cloudflare Pages front door is live at:

<https://heatsafe-2030.pages.dev>

It forwards every browser request through the single Cloudflare Service Binding `HEATSAFE -> heatsafe-2030`. It does not proxy through the public `workers.dev` URL.

## Architecture

```text
Browser
  -> heatsafe-2030.pages.dev
  -> Pages catch-all Function
  -> HEATSAFE Service Binding
  -> frozen heatsafe-2030 Worker
```

The Pages Function passes the original `Request` directly to `context.env.HEATSAFE.fetch()`. It contains no HeatSafe business logic, science data, Agent implementation, response rewriting, or SSE buffering.

| Field | Value |
| --- | --- |
| Pages project | `heatsafe-2030` |
| Production URL | <https://heatsafe-2030.pages.dev> |
| Deployment ID | `3aa4b238-caaf-4d3f-9023-74e90ead38f4` |
| Deployment URL | <https://3aa4b238.heatsafe-2030.pages.dev> |
| Service Binding | `HEATSAFE -> heatsafe-2030` |
| Additional bindings | 0 |
| Pages secrets | 0 |

The downloaded production configuration independently confirmed that `HEATSAFE -> heatsafe-2030` is the only production binding.

## Frozen Worker

| Field | Value |
| --- | --- |
| Worker URL | <https://heatsafe-2030.cyrus-ai-lab.workers.dev> |
| Worker version | `6debc47a-79eb-4b5a-8a64-08423d19b776` |
| Worker modified | NO |
| Worker redeployed | NO |
| GitHub release | `competition-deploy-v2` |
| Annotated tag object | `f4a3aa903750655eead11369c9e63a52b8831770` |
| Tag target | `0e63f46aaaaafa1850a6a546d2f46794452eee54` |
| GitHub release modified | NO |

Read-only Cloudflare and GitHub checks confirmed the Worker version and annotated v2 tag remain unchanged.

## Parity

| Gate | Result |
| --- | --- |
| Local Pages vs local Worker | 33/33 EXACT |
| Public Pages vs public Worker | 33/33 EXACT |
| Public Pages vs Python Agent oracle | 19/19 EXACT |
| Public Action oracle | 2/2 EXACT |
| Public SSE oracle | 3/3 EXACT |
| Public tools | 8/8 |
| Grids | 400 |
| Analyzable land | 315 |
| Water excluded | 85 |
| SPA fallback | PASS |
| JSON API 404 | PASS |

The SSE comparisons preserved `Content-Type: text/event-stream`, canonical event order, token reconstruction, refusal behavior, and invalid-grid error events.

## Browser Acceptance

| Gate | Result |
| --- | --- |
| React rendering | PASS |
| MapLibre rendering | PASS |
| Selected-grid interaction | PASS |
| Action UI | PASS |
| Agent drawer | PASS |
| Agent SSE answer | PASS |
| Runtime exceptions | 0 |
| Critical browser errors | 0 |
| Critical failed requests | 0 |
| Unexpected origins | 0 |
| External map sources | 0 |
| Browser requests to `workers.dev` | 0 |

The final strict browser run had two noncritical Google Fonts connection failures; local font fallback rendered the application normally. The application, API, map, Action, and Agent requests all stayed on `heatsafe-2030.pages.dev`.

An automated no-proxy HTTPS request to the Pages health endpoint returned 200. The required user-side SJTU/mainland browser check remains `PENDING_USER_MANUAL_TEST` because this environment cannot stand in for the user's exact network path.

## Security and Cost

| Field | Value |
| --- | --- |
| Secret audit | PASS |
| Public secret exposure | NONE |
| API/GLM keys | 0 |
| Paid bindings | 0 |
| Public provider | NONE |
| Optional provider | `glm-5.3-flash` (disabled) |
| Model API called | NO |
| Database required | NO |
| Workers plan | FREE |
| Fixed monthly cost | USD 0 |

The Pages front door uses the same shared account-level Workers Free quotas as the existing Worker. The zero-cost result is within those quotas and is not a claim of unlimited free usage.

## CPU Observation

The final Cloudflare Analytics snapshot covered 117 successful HeatSafe invocations with zero errors:

| Metric | Value |
| --- | --- |
| CPU P50 | 0.787 ms |
| CPU P99 | 6.724 ms |
| CPU maximum | 8.922 ms |
| Free limit | 10 ms/invocation |
| Acceptance | PASS |

## Manual Gate

`MAINLAND_DIRECT_ACCESS = PENDING_USER_MANUAL_TEST`

The remaining check is to disable the user's proxy/TUN on the SJTU network and open <https://heatsafe-2030.pages.dev> in a normal browser.
