# M6.9.2 TypeScript Worker behavioral parity correction

Status: **PASS**. The isolated Cloudflare provider-none runtime now matches the frozen Python provider-none implementation for the accepted oracle suite. No Cloudflare deployment, login, remote resource, model call, source-repository change, or science change occurred.

## Root causes

M6.9 approximated the Python runtime in a single TypeScript file. Its router omitted canonical guard and query rules; Evidence IDs were assigned only in selected paths; Action cards omitted guidance and Evidence binding; map actions were absent; validation was hard-coded to PASS; and an invalid-grid exception escaped before the SSE generator could emit its error event. The existing nine snapshots were never exercised as differential assertions.

The correction splits the isolated runtime into explicit contracts, tools, Actions, validator, Agent/router and HTTP entry modules. All user-visible tool results now pass through one request-local `EvidenceLedger`. Action recommendations use the canonical catalog, guidance registry, support refs and deterministic rank order. The Python validator's actual citation, numeric-grounding, forbidden-scope and map-action rules are implemented in TypeScript. The stream endpoint now retains its event envelope for Agent errors.

## Oracle and red phase

The expanded oracle was generated directly from commit `c6856e43463f245e38b857470b0f3c6466a4c2cd` with `provider=None`: 9 tool cases, 19 Agent cases, 2 Action API cases and 3 SSE cases, plus 4 direct validator cases. It strips only request UUID, timing fields and runtime qualification trace. The initial six targeted tests all failed, proving coverage of the M6.9.1 findings before implementation.

After correction, all 37 comparisons are exact: 9/9 tool data and Evidence, 19/19 Agent tool selection/Evidence/map actions/validation/mode/provider/model and deterministic answer, 2/2 Action API payloads, 3/3 SSE event contracts, and 4/4 validator results. `EXACT=37`, `SEMANTICALLY_EQUIVALENT=0`, `FAIL=0`.

## Verification

- Cloudflare TypeScript tests: 16/16 pass across runtime smoke, targeted parity and complete differential suites.
- Frontend baseline: 32/32 pass; TypeScript and Vite production build pass.
- Wrangler 4.38.0 local runtime: pass at `http://127.0.0.1:8787`.
- Static HTML/assets and SPA fallback: pass. Unknown `/api/*`: JSON 404.
- Counterfactual refusal, constrained query, selected-grid Action response, request-local Evidence IDs, real validator and invalid-grid SSE error: pass in the actual Wrangler runtime.
- Worker bundle: 971,183 bytes. Frozen science hashes match exactly. Static secret scan found no Provider key, GLM endpoint or private key.

Single-sample loopback wall times ranged from 2.5 ms to 16.0 ms for the observed routes. These are not CPU measurements and do not demonstrate compliance with Cloudflare Free's CPU allowance. The public runtime remains `PUBLIC_PROVIDER=NONE`; `glm-5.3-flash` remains an unconfigured optional future provider.

`READY_FOR_FREE_CLOUDFLARE_DEPLOY = YES`

`CLOUDFLARE_10MS_CPU_ACCEPTANCE = NOT_PROVEN_LOCALLY`

`PUBLIC_DEPLOYMENT_EXECUTED = NO`

`PUBLIC_URL = null`
