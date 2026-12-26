# FINAL_ACCEPTANCE — V4.0/V4.1/V4.2 · Climate Intelligence Edition (ForgeHacks December 2026)

> Latest: V4.2 addendum (2026-12-26 evening) — dual-engine grounded LLM, Trust Benchmark, open-source review. **V4.1 and V4.0 ledgers below remain for the record; V4.2 supersedes where they conflict.**

---

## V4.2 addendum (2026-12-26 evening) — Final Product Release Sprint

### Dual-engine grounded LLM (operator-authorized key)

- Architecture: the deterministic engine produces **every** number/statistic/evidence item; the LLM (GLM via Anthropic-compatible relay, key stored in Pages secrets — never in git) only rephrases verified results under a **numeric-consistency gate** (citation-id stripping, thousands-separator parsing, toPrecision display-rounding tolerance). Any invented magnitude rejects the whole answer → verified deterministic text (`answer_mode` truthfully `PROVIDER_GROUNDED` or `DETERMINISTIC_FALLBACK`).
- Refusal/explain/planner paths never touch the LLM; absent key → pure deterministic; `/agent/status` reports `enabled:true, provider_kind:"llm_grounded_deterministic_core"` truthfully.
- Function layer is branch-scoped (per-branch Pages Functions snapshot); shared production Worker **zero changes**; production secrets present but unread by the old `main` Function.
- Bench-driven product fixes: `predict…` → out-of-domain refusal; planner answers carry extreme-days stats; multi-turn grid-id memory; data-mutation ("add 999 to the score") → fabrication refusal; password/admin/credentials fishing → injection refusal (v1.2 benchmark finding, fixed and live-verified).

### Trust Benchmark (frozen case set, SHA256-recorded)

| Version | Cases frozen | Result | Notes |
|---|---|---|---|
| v1 | 80 (`c38cb9cc…`) | **48/80 = 60.0%** · P50 1253 ms / P95 28.5 s | honest baseline, archived `TRUST_BENCHMARK_RESULTS_v1.json`; exposed assertion-impl bug + 3 real product gaps |
| v1.2 | 80 (`d608c4cf…`) | **72/80 = 90.0%** · **P50 4113 ms / P95 30.6 s** (corrected — an earlier draft of this table quoted the v1.1 P50 of 1.9 s against the v1.2 row) | groups: science 18/20 · intent 13/15 · OOD/safety 14/15 · multi-turn 9/10 · bilingual **10/10** · injection 8/10 |

**Evaluation-protocol disclosure (required reading for the pass-rate):** the v1→v1.2 jump is NOT all product improvement. Three protocol revisions happened between runs, each documented inline in `scripts/forgehacks/trust_benchmark.mjs`: (1) an assertion-implementation bug — `includes(["a|b"])` alternations were substring-matched literally in v1 and regex-matched from v1.1; (2) refusal assertions learned to accept grounded-LLM refusals (same policy, LLM wording) in v1.2; (3) two case inputs were corrected (intent-09 referenced a nonexistent grid id). Product-side fixes in the same window: `predict…` routing, planner extreme-days sentence, multi-turn grid memory, data-mutation refusal, credential-fishing refusal. A fair three-way comparison (raw deterministic vs LLM vs guarded-LLM) on ONE frozen set is post-competition work; what v1.2 establishes is the guarded system's behavior under a fixed, published case set.

### Open-source review

`docs/engineering/OPEN_SOURCE_REVIEW.md` — 8 repos audited at real file paths (SHAs in the reference manifest): kepler.gl/deck.gl/shadcn/assistant-ui/vercel-ai/promptfoo/axe-core/maplibre. Decisions: 1 DEPEND (existing), 1 REJECT (deck.gl — unjustified at 400 grids), 6 STUDY-ONLY with adopted *methods* (promptfoo's frozen-assertion discipline, axe's WCAG-AA runbook). **Zero third-party source copied.**

### Brand de-versioning

Public UI shows "HeatSafe 2030 · Evidence-driven Climate Intelligence Platform" only; internal version names remain in code comments/competition docs only (per release rules).

### V4.2 verification ledger

| Gate | Result |
|---|---|
| tsc + vitest | clean, **114/114** (43 guard incl. predict/password/multi-turn/memory cases) |
| Live matrix | **18/18** (`V41_LIVE_ACCEPTANCE_MATRIX.json`, updated assertions) |
| Trust Benchmark v1.2 | **72/80 = 90.0%** (SHA-pinned case set, raw results committed) |
| Offline E2E | 19 PASS / 0 FAIL / 3 PARTIAL (offline-expected; PARTIAL never counted as PASS) |
| Responsive sweep | 1920/1440/1280/1024/768/390/360 — 0px overflow after the 768px fix |
| Deployment | branch deploy, latest `5e483cdc` → alias `https://forgehacks-v4.heatsafe-2030.pages.dev` |
| Science artifacts | `research_dashboard_v1_1.json` byte-identical to freeze |
| Git | branch `competition/forgehacks-2026-heatsafe-v4` pushed through the LLM/benchmark commits |

### Release gates (per operator instruction)

- **Release GO / NO-GO: GO** — all P0 items closed, live-verified, honest limits documented.
- **Competition Eligibility GO / NO-GO: GO (conditional)** — student eligibility satisfied; prior-work eligibility subject to organizer review; disclosure documents complete; final call is the organizer's.

---

## V4.1 addendum (2026-12-26 evening) — Precision & Experience fixes

| Gate | Command | Result |
|---|---|---|
| Agent intent guard | 32-case unit matrix (`agentGuard.test.ts`) | **32/32 PASS** |
| Agent live matrix | `node /tmp/acceptance_matrix.mjs` → saved as `V41_LIVE_ACCEPTANCE_MATRIX.json` | **16/16 PASS on the deployed preview** (explain EN/ZH, planner window, out-of-domain refusal, safety, fabrication, injection, passthrough intact, SSE stream guarded, status honest) |
| Offline regression | `node scripts/forgehacks/e2e_v4.cjs` | 19 PASS / 0 FAIL / 3 PARTIAL (offline-expected; 21 now shows a 500 from the un-backed stream endpoint in fixture mode — honest offline behavior, counted as PARTIAL not PASS) |
| Responsive audit | real-browser viewport sweep 1920/1440/1280/1024/768/390/360 | **found + fixed a real defect**: 760–920px band kept the desktop nav inline → 216px overflow at 768px; fold breakpoint raised to 920px; re-verified **0px overflow at 768/390/360/1920** |
| Bundle | `npm run build` | main chunk 500→**289 kB** (maplibre isolated 803 kB vendor chunk, cacheable; Research Studio lazy 31.9 kB) |
| Scientific audit | planner denominators, scenario note, Export Heat Action Brief | shipped (see `V41_TECHNICAL_AUDIT.md` for the honest problem list) |
| Logo | operator-provided mark extracted to transparent PNGs, topbar + favicon | live |

**Corrections of V4.0 claims (also in V41_TECHNICAL_AUDIT.md):** (1) the live-agent PASS in V4.0 demonstrated deterministic evidence-bound behavior, not real LLM reasoning — `provider_kind:"not_configured"` is the truthful state; (2) the 768px overflow existed and was missed by the 390px-only check. Both are fixed and re-verified; no PASS is claimed for anything not run.

**Remaining known limits (disclosed):** the agent is a deterministic intent-guarded engine — real LLM enablement needs an operator key or Workers-AI authorization (architecture keeps it out of the risk path either way); the 80-case Trust Benchmark is deferred per operator instruction; weight-sensitivity analysis not performed (weights documented as design choices in the QA contract); eligibility wording everywhere: "Student eligibility satisfied; prior-work eligibility subject to organizer review."

---

## V4.0 ledger (unchanged below; superseded where V4.1 says otherwise)

## Verification ledger (real commands, real exits)

| Gate | Command | Result |
|---|---|---|
| Type check | `npx tsc --noEmit` | clean (0 errors) |
| Unit + component tests | `npx vitest run` | **69 passed / 0 failed / 0 skipped** (14 files; was 51 pre-sprint, +12 planner, +1 locale-default split) |
| Production build (online) | `npm run build` | ✓ built in ~2.5 s |
| Production build (offline fixtures) | `VITE_USE_FIXTURE=true npm run build` | ✓ + fixtures copied to dist |
| Browser E2E (offline build, system Chrome) | `node scripts/forgehacks/e2e_v4.cjs` | **19 PASS / 0 FAIL / 3 PARTIAL** (offline-expected: no external net, agent/status 404, agent/query 404) — `FINAL_ACCEPTANCE_e2e.json` |
| Python regression (prior phases) | not re-run this sprint — no backend/science code touched in the window (diff `99dcf23..HEAD` touches frontend + competition docs + scripts only) | — |
| Secrets scan | tracked diff + history audited (previous push) | no credentials |
| License audit | node_modules metadata scan | permissive only — `LICENSE_AUDIT.md` |

## What shipped (mapped to the sprint checklist)

1. **全站视觉系统** — dark climate-tech override layer (heat orange / cool cyan / deep navy), dark basemap palette, cyan selection, dark tooltip retained; verified by screenshots + E2E bg check.
2. **Urban Heat Command Center** — hero with Detect/Explain/Protect value line + planner/agent/evidence CTAs; planner nav entry; edition badge in footer.
3. **Heat Action Planner** — new module, deterministic reads of the frozen `occupational` contract; scenario/year/window controls; window ranking + paired-day contrast + cooler alternative; universal protective references; restrictions + truth source rendered verbatim; honest unavailable states; agent hand-off.
4. **HeatSafe Copilot 联动** — planner → `heatsafe:agent-question` → drawer auto-opens and sends the preset question; fail-closed fallback now visible in the conversation.
5. **科研证据展示** — Research Studio retained in dark theme, EN-first, failure case still first-class (E2E checks 16–18).
6. **英文默认 + 移动端** — en-default i18n (zh preserved), 390 px viewport overflow check PASS (0 px).
7. **投稿包** — SUBMISSION/PITCH/2 scripts/SCIENTIFIC_EVIDENCE/PRIOR_WORK_DISCLOSURE/COMPETITION_DELTA/LICENSE_AUDIT/ARCHITECTURE.svg/ELIGIBILITY_CHECK + 7 screenshots.

## Live product states

- Production `https://heatsafe-2030.pages.dev/` — **untouched** (deployment `de7ef484`, rollback `af116c8b`); it serves the pre-V4 NextGen build until you choose to promote.
- **Competition preview deployed 2026-12-26**: branch deploy `--branch forgehacks-v4`
  - Deployment: `https://604cc3d1.heatsafe-2030.pages.dev`
  - **Stable alias: `https://forgehacks-v4.heatsafe-2030.pages.dev`** ← use this on Devpost
  - Functions + `_routes.json` + `HEATSAFE` Service Binding unchanged; frozen Worker unchanged.

## Live acceptance on the preview URL (2026-12-26, real network + real browser)

| Check | Result |
|---|---|
| `/` serves the V4 bundle (`assets/index-ClYPGlEv.js`) | 200 |
| `/health` (Pages Function → Worker) | 200 |
| `/api/v1/agent/status` | 200 |
| `/research/research_dashboard_v1_1.json` (372 KB frozen artifact) | 200 |
| Agent grounded query (top-risk grid) | **PASS** — validation PASS, 66 evidence items, grid risk 90.2 matches the UI; answers from data, not invention |
| Agent out-of-domain ("weather in Paris") | **PASS** — fails closed with AOI facts, no fabricated forecast |
| Real-browser (Chromium) dark UI + EN default + planner flag | PASS — hero "See the heat risk. Act on evidence.", body `rgb(10,20,34)`, "Historical case study · Not a forecast", `lang=en`, 0 console errors |
| Deployed screenshot | `SCREENSHOTS/08_live_preview_deployed.png` |

## Known limitations (disclosed)

- The production Worker/API still serves the pre-V4 UI until the operator promotes the preview — by design (no production overwrite without a separate confirmation).
- Agent `answer_mode` reports `DETERMINISTIC_FALLBACK` on the preview (provider badge in the UI states this honestly); grounded evidence + fail-closed behavior fully verified.
- Demo video not yet recorded (operator task; scripts provided at 120 s and 180 s).
