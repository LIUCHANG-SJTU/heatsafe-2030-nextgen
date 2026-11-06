# HeatSafe 2030: M6.8 zero-cost deployment feasibility

Audit date: 2026-09-17, Asia/Shanghai. Team: 热韧智行.

## Decision and scope

No production code, frozen commit, science, Git history, model, PPT or cloud resources were changed. Only these requested reports were added to the research workspace. Tools, selective source copies and local frontend build outputs are in `/tmp/heatsafe-cf-feasibility.Byd7uK`; they are not committed.

**Public zero-cost acceptance is NOT passed.** This is an unclosed runtime gate, not evidence that a paid resource was used or is required. Estimated required fixed platform cost of the conditional Workers Free design is $0, within Free limits, with no model provider or paid domain. The Cloudflare account/Workers plan was not inspected.

Option B is a conditional *implementation-design candidate*, not an approved deployment. Option A still has the first priority if actual WASM compatibility and acceptable Free CPU risk can be proven. No full TypeScript port was implemented. No model calls or new Agent benchmark ran.

## Current official constraints

| Item | Current documented Free limit or behavior |
| --- | --- |
| Dynamic requests | 100,000/account/day, resets midnight UTC; shared with Pages Functions |
| HTTP CPU | 10 ms/invocation; network wait is excluded, serialization/validation is not |
| Memory | 128 MB/isolate, including heap/WASM allocations |
| Worker bundle | **64 MiB uncompressed**; current limits page says no compressed-size limit |
| Startup | 1 second global-scope parse/execute limit; not the per-request CPU budget |
| Outbound | 50 subrequests/invocation; 6 connections simultaneously awaiting headers |
| Variables/secrets | 64 total/Worker; 5 KB each |
| Static assets | 20,000 files/version, 25 MiB/file; storage no additional cost |
| Static requests | Free and unlimited only if static serving does not invoke Worker |
| Pages builds | 500/month, one concurrent, timeout 20 min; files also 20,000/25 MiB |
| HTTP/SSE duration | No hard wall limit while client connected; CPU and request quotas still apply |
| Python status | **Beta**, `python_workers` flag required; FastAPI explicitly supported via ASGI |
| Python packages | Pure Python, compatible PyEmscripten wheels, or Pyodide packages |
| Python filesystem | Ephemeral in-memory, not a Docker filesystem or persistent store |
| Python HTTP | Docs list aiohttp, httpx2, platform fetch; existing httpx network Provider unverified |
| Fetch | Run in request handler, not global scope; network wait is not CPU |

Free is bounded availability, not unlimited compute. Quota exhaustion returns errors (general limits: 1027; Worker-first static routing: 429). CPU exhaustion can terminate the invocation with 1102. An application fallback cannot rescue an invocation killed by platform limits. No paid upgrade, Containers, D1/KV/R2/DO, persistent disk or billable AI dependency is needed by the candidate design.

The official FastAPI frontend example uses `run_worker_first=true`, which invokes Python for all asset requests. Do **not** copy that routing choice into this zero-cost design. Current schema supports selective `run_worker_first=["/health", "/api/*"]`, with static-first serving and `not_found_handling="single-page-application"` elsewhere. Unknown `/api/*` must still return API errors, not SPA HTML.

## Actual dependency graph

An AST audit of `app.api.demo`, `app.api.actions` and `app.api.agent`, including parent package initializers and conditional imports, reaches 99 application modules. This is conservative import reachability, not a claim that every module executes on every request.

External imports include numpy, pandas, Rasterio, Shapely, pyproj, planetary-computer/STAC, requests/httpx, affine, Pydantic, dotenv and FastAPI. Therefore the **current entrypoint cannot simply drop scientific dependencies** without isolating its imports.

Coupling roots:

- `backend/app/agent/__init__.py` imports the legacy `HeatSafeOrchestrator`.
- `backend/app/dependencies.py` imports legacy orchestration even for new Demo/Agent routes.
- Scientific tool package initializers load acquisition and processing modules transitively.
- `backend/app/agent/providers/__init__.py` imports optional network implementations.

The actual new serving core (`DemoRepository`, `HeatSafeQueryService`, action service, GroundedAgent, renderer, validator and Evidence) can be isolated from those roots. Its third-party requirements reduce to Pydantic and optional dotenv; ASGI/API add FastAPI/Starlette. Frozen Demo/Agent business logic does not require pandas, Rasterio, Shapely, GeoPandas or numpy. Acquisition, reprojection, aggregation, risk generation and scientific audits remain offline. No original dependency list was changed.

Workers environment bindings are not assumed to populate `os.environ`; AgentSettings needs an explicit bindings adapter for any future provider. Do not copy `backend/.env` or assume local process environment precedence works unchanged on Workers.

## Python spike: measured versus unverified

Temporary project: `/tmp/heatsafe-cf-feasibility.Byd7uK/python`.

Selective deployment source and exact frozen JSON/GeoJSON were copied; no .env/key/raw data/reports were copied. Only temporary agent/provider package initializers were isolated. The minimal ASGI app exposes health, summary, one grid lookup, grounded fallback and an Evidence/SSE probe. These wrappers are **not full production API parity** (e.g. the query probe wraps the response for measurement).

Native smoke reused the actual GroundedAgent and its tools/renderer/validator:

| Check | Result |
| --- | --- |
| Frozen grid count | 400 |
| Selected Top-1 ID | `M4B-R-5EEC8B7710-G-R16-C13` (not abbreviated `R16-C13`) |
| Chinese inspection | DETERMINISTIC_FALLBACK, 17 Evidence entries, validation PASS |
| Scientific packages loaded | None of numpy/pandas/Rasterio/Shapely/GeoPandas |
| Native initialization process CPU | 6.454429 ms, one sample after isolation |
| Native one-query process CPU | 0.43289 ms, one sample after isolation |

Those timings are **native CPython, not WASM or Cloudflare CPU measurements**. The native probe used Pydantic 2.13.5; WASM target is 2.10.6, so no cross-version parity claim is made. These are small deployment probes, not an Agent benchmark.

Official tooling was installed only in temporary directories: uv 0.12.15, workers-py 1.17.3, SDK 1.8.4. Current compatibility date initially selected Python 3.14; GitHub/Pyodide downloads had TLS EOF failures. The temporary date was pinned to 2026-09-07 for Python 3.13. Official 0.29.4 build environment and 0.28.3 package index were used by the CLI.

Transport failures were retried with authorization, temporary cache paths and system certificates, never by disabling TLS validation. Official Pyodide wheels for Pydantic 2.10.6 and pydantic-core 2.27.2 were downloaded through curl; hashes matched the official index:

- Pydantic: `6773062f6635c42f052e4e836edd4ff433c0718b2dee6714d684786e59b756eb`.
- Pydantic-core WASM: `3695112ef99b222e48e0a2837b055ec818b43ff5e2e0802e99f5d6d2dd36af7b`.

Pyodide resolution passed with 11 requirements, and the WASM packages were installed in `python_modules` (about 9.2 MiB). pywrangler's subsequent native auxiliary install failed fetching pyodide-py metadata. This does **not** establish package incompatibility. A direct `npx wrangler dev --local` installation was retried with network authorization, but ended with **npm EIDLETIMEOUT** reading the `registry.npmjs.org/wrangler` response body after over five minutes. The registry's latest version metadata was readable through curl (4.132.0); no Wrangler binary installation, Worker startup or local HTTP/SSE acceptance was completed. No temporary process is left running.

**Python compatibility: UNCERTAIN. Free CPU risk: HIGH/unclosed.** There is no measured over-budget result. Risks are ASGI/Pyodide overhead, first-request hash/parse of 1,937,352 artifact bytes, 400-feature modeling/serialization, Evidence validation and SSE framing under 10 ms. Pre-initialized snapshots or exact pre-generated response bodies might help, but were not tested. Bundle size, runtime memory and actual Free CPU compliance remain unmeasured; 9.2 MiB vendor size is not the final Worker bundle or memory usage.

## TypeScript estimate: no implementation

The isolated reference closure contains 26 core module units, 172 functions, 4,505 lines and 236,510 source bytes. This includes live planning/finalizer logic; excludes the API wrapper/model adapters and optional HTTP provider implementation. Not all functions are necessary for a provider-disabled minimum; a precise scoped port plan is needed before coding.

| Classification | Components |
| --- | --- |
| DIRECT_PORT_SIMPLE | Frozen JSON/index, lookup/filter/sort, risk display only, Evidence objects/ledger, renderer/templates, validator rules, fallback router |
| PORT_MODERATE | Semantic/completeness contracts, evidence completion/arbitration, terminal finalizer gates, SSE/backpressure/disconnect behavior |
| PROVIDER_ADAPTER | OpenAI-compatible fetch; optional glm-5.3-flash, disabled by default |
| OFFLINE_NOT_PORTED | Scientific acquisition/processing/risk generation and raw rasters |

Expected uncompressed Worker bundle: roughly 2-5 MiB including frozen data/adapters/validation dependencies, excluding frontend static assets. This is an estimate, not a bundled TS result. Lookup is O(1), filters O(400), sorting O(n log n) for <=400 records; exact pre-generated API bodies could avoid repeated geometry serialization. Native JS avoids Pyodide interpreter/ASGI overhead, making B a safer expected Free runtime, **not a proven 10 ms PASS**.

Parity hazards: Python/JS rounding and percent formatting; None/missing/null/coercion; Unicode/regex guards; stable ties; comparison sign (peer minus reference); water exclusion; ActionPriority signals/order; request-local Evidence IDs bound to metric/grid/value; semantic and terminal gates; SSE evidence envelope/done/error and validation-before-token contract. Existing validator is a practical guard, not a universal semantic proof; do not weaken it or overclaim it.

## Frontend/static feasibility

The exact deployment frontend (MapLibre 6.9.0) was copied and built in `/tmp/heatsafe-cf-feasibility.Byd7uK/frontend`, not in either original repository.

- TypeScript and Vite build: PASS. Existing tests: **32/32, 10 files**.
- Static output: **3 files, 1,382,226 bytes total; largest JS 1,273,965 bytes**.
- Every file is below 25 MiB; count is far below 20,000.
- Vite's >500 kB chunk warning is advisory, not a Cloudflare asset limit failure.
- MapLibre uses bundled local style/GeoJSON, no paid tile/glyph/sprite endpoint.
- Empty `VITE_API_BASE_URL` retains same-origin API/SSE; hash/root navigation can be retained.
- No UI/source changes were made. Public browser/map/SSE acceptance was not run.

Workers Static Assets is the preferred single-origin static path. Pages can also host this Vite output for free, but same-origin API routing has to be explicitly designed if a separate Worker/backend is used.

## SSE and secrets

Official Streams API supports response streaming. SDK 1.8.4 `workers/asgi.py` explicitly creates a TransformStream on ASGI `more_body=True`, so StreamingResponse is supported by the adapter. End-to-end local WASM/SSE is not yet verified. Preserve existing completed-and-validated answer framing, not raw provider token streaming. CPU limits do not disappear while streaming.

No credential file was copied, no real key was read/printed, no cloud login ran, and provider is explicitly None in the spike. High-confidence credential patterns across copied source/config/frontend bundle matched **0 files**. This scoped scan is not proof against every possible secret format; public response security acceptance is still outstanding. Optional future credentials belong only in Workers server secret bindings, never VITE_* or frontend assets.

## glm-5.3-flash: official cost/usage facts

Research configuration remains `openai_compatible`, `glm-5.3-flash`, Coding base URL `https://open.bigmodel.cn/api/coding/paas/v4`. It was not changed and the model was not called.

Official Coding Plan FAQ explicitly says self-built applications, websites, bots and SaaS must use standard API services; calls outside supported tools do not enjoy Coding Plan quota. Usage notes say unsupported-tool use can restrict subscription rights. Therefore HeatSafe public visitors are **not confirmed eligible for Coding Plan**; do not use it as public free inference.

GLM-5.3-Flash is documented for standard Model API and listed in pricing at **0.8 RMB input / 2.8 RMB output per million tokens**. Free cache storage is not free inference. Other models listed free were not substituted.

| Classification | Finding |
| --- | --- |
| CODING_PLAN_INCLUDED | Supported coding tools/products only; not HeatSafe public website |
| NORMAL_API_FREE_CREDIT | Not confirmed for this account/model |
| PROMOTIONAL_CREDIT | Existence, model scope, expiry and remaining account credit unverified |
| Monthly/developer free quota | No confirmed glm-5.3-flash public entitlement in reviewed docs |
| Competition/student/research credits | Not confirmed in reviewed official docs; not proof none exists |
| Coding trial card | 2,000 coding points described; not standard public API credits |
| PAID_API | Yes for standard glm-5.3-flash |

Official fee FAQ describes resource-pack consumption followed by cash balance. A finite gifted resource pack is not itself a hard zero-charge safety mechanism. Public default therefore stays **Provider NONE / DETERMINISTIC_GROUNDED_FALLBACK**. glm-5.3-flash remains OPTIONAL_PROVIDER_NOT_ENABLED. Later enabling it requires verified legal public entitlement and a hard nonbillable exhaustion policy; no model/provider switch was made.

## Exactly three options

| Criterion | A: Static Assets + Python | B: Static Assets + TS | C: Static frontend + free external backend |
| --- | --- | --- | --- |
| Mandatory cost | 0 within Free, no provider | 0 within Free, no provider | Conditional 0, account/payment/quotas must be checked |
| Expected reliability | Uncertain runtime/free gate | Better runtime fit, port unproven | Lower: idle sleep/restarts/suspension |
| Compatibility | Supported FastAPI; import/env/filesystem adapters | Native fetch/streams, no scientific packages | Canonical Docker reusable; actual build untested |
| Effort | Lower port, not lift-and-shift | Moderate/high precise port | Lower backend work, higher two-platform operations |
| Agent fidelity | Best direct reuse potential | Needs strict parity, not assumed | Canonical reuse, provider disabled |
| SSE | SDK supports, local unverified | Native supports, protocol parity required | FastAPI supports; cross-origin/proxy test required |
| Secrets | Binding adapter, no default key | Binding, no default key | Server env, no default key |
| Cold/runtime risk | High unclosed 10 ms/128 MB | Lower expected overhead, still bounded | High judge-first-access latency |
| Competition fit | Only after compatibility+CPU gate | Conditional design candidate | Reserve only if A/B fail |

For C, Render Free is the documented example, not a selected service. Official docs state 15 min idle sleep, roughly 1 min wake, 750 free instance hours/workspace/month, possible restarts and outbound/build quotas. Without payment method, exhaustion suspends services/disables builds rather than overage billing; with a payment method, documented overage billing may occur. No Render account/resource was inspected or configured. No paid option was selected.

## Gates and stop condition

Recommended next **design candidate**: Workers Free Static Assets + a precisely scoped TS read-only grounded runtime. A remains preferable only if actual compatibility and acceptable Free CPU budget are established. B requires canonical parity before any deployment; C remains reserve, not selected.

Still open: actual Worker startup, frozen data inclusion/path layout, local HTTP/Evidence/SSE, actual Workers CPU/memory/startup, full frontend/8-tool parity, account Free status, optional provider's legitimate nonbillable quota. Design can proceed with explicit gates, but **deployment readiness is NO**. Public URL is null. Do not infer authorization to port, push or deploy from this report.

Both repository hashes match the required JSON/GeoJSON hashes, and the deployment branch/tag remain at `c6856e43463f245e38b857470b0f3c6466a4c2cd`. No source reset, dependency cleanup, benchmark, Git write, cloud resource or model call occurred.

## Official sources

- [Workers limits](https://developers.cloudflare.com/workers/platform/limits/) and [pricing](https://developers.cloudflare.com/workers/platform/pricing/).
- [Static Assets billing](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) and [routing bindings](https://developers.cloudflare.com/workers/static-assets/binding/).
- [Python status](https://developers.cloudflare.com/workers/languages/python/), [FastAPI](https://developers.cloudflare.com/workers/languages/python/packages/fastapi/), [packages](https://developers.cloudflare.com/workers/languages/python/packages/), [stdlib](https://developers.cloudflare.com/workers/languages/python/stdlib/) and [runtime/snapshots](https://developers.cloudflare.com/workers/languages/python/how-python-workers-work/).
- [Fetch](https://developers.cloudflare.com/workers/runtime-apis/fetch/), [Streams](https://developers.cloudflare.com/workers/runtime-apis/streams/) and [secrets](https://developers.cloudflare.com/workers/configuration/secrets/).
- [Pages limits](https://developers.cloudflare.com/pages/platform/limits/) and [Functions pricing](https://developers.cloudflare.com/pages/functions/pricing/).
- [Coding Plan FAQ](https://docs.bigmodel.cn/cn/coding-plan/faq) and [usage notes](https://docs.bigmodel.cn/cn/coding-plan/usage-notes).
- [GLM-5.3-Flash](https://docs.bigmodel.cn/cn/guide/models/vlm/glm-5.3-flash), [pricing](https://docs.bigmodel.cn/cn/guide/start/pricing), [quick start](https://docs.bigmodel.cn/cn/guide/start/quick-start), [fee FAQ](https://docs.bigmodel.cn/cn/faq/fee-issues), [registration](https://docs.bigmodel.cn/cn/faq/registration-login), [developer equity](https://docs.bigmodel.cn/cn/guide/platform/equity-explain).
- [Official Pyodide Pydantic index](https://index.pyodide.org/0.28.3/pydantic/) and [core index](https://index.pyodide.org/0.28.3/pydantic-core/).
- [Render Free limitations](https://render.com/docs/free).
