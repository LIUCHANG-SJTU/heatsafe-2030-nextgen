# V41_TECHNICAL_AUDIT — honest audit of the V4.0 report and live behavior

> Date: 2026-12-26 · Auditor instruction: operator review of V4.0. The V4.0 final report used "全部通过/完美渲染" language that overstated several results. This document corrects the record with root causes. All findings below were re-derived from actual source code (`heatsafe-2030-deploy/cloudflare/src/agent.ts`, `tools.ts`) and live-preview requests — not from the earlier report.

## 1. The live agent test did NOT demonstrate real LLM reasoning

`GET /api/v1/agent/status` → `{enabled: false, provider_kind: "not_configured"}`. Source: `cloudflare/src/agent.ts:35` **hardcodes** `enabled:false` — and `answerAgent()` contains **no LLM path at all** (`provider:"deterministic"` is hardcoded; `fallback_reason:"PROVIDER_NOT_CONFIGURED"`). The deployed architecture is a deterministic tool-routing engine **by design** (deployment record: `PUBLIC_PROVIDER=NONE`, free-tier, no model keys).

**Correction:** V4.0's "Agent 实测 PASS" claims demonstrated *deterministic, evidence-bound behavior*, not real model inference. Nothing in the current stack proves an LLM works, and no material may claim it does. Real LLM enablement requires an operator decision (provider key or Cloudflare Workers AI binding) — recorded as a blocker, not silently worked around.

## 2. Single-grid explanation was mis-routed to a batch filter

Question: *"Why is grid M4B-R-…-G-R16-C13 classified as high risk?"* (with `context.selected_grid_id` set). Root cause in `route()` (agent.ts:20): the filter-keyword list contains `"high risk"`, and **query-intent matching runs before the selected-grid explain fallback** — so the text matched `query_grids` (batch filter) instead of `explain_risk`. The answer "共找到 79 个满足全部条件的格网…" was a correct rendering of the WRONG intent.

## 3. English locale produced Chinese answers

Root cause in `render()` (agent.ts:29): `renderQuery(result)` and `renderActions(result)` are called **without the locale argument** and their templates are Chinese-only. `fallbackGrid`/`fallbackSummary` handle locale correctly; query/action renderings do not.

## 4. Out-of-domain questions were answered with irrelevant AOI statistics

"Paris weather next Tuesday" matches no guard list (no weather/forecast tokens exist in `scenarioRequest`/`injectionRequest`/route keywords), falls through to the final `return {result:summaryTool()}` — a Hangzhou grid summary presented as an answer. This is **答非所问**, not fail-closed refusal. The V4.0 report called this "域外兜底不编造" — the *no-fabrication* half is true, but a real refusal must SAY "out of coverage", not substitute different data.

## 5. `validation: PASS` + 66 evidence items ≠ semantic correctness

The validator (`validator.ts`) checks answer↔evidence citation consistency, not intent correctness or relevance. The query response carried 66 evidence items for a 10-row batch result — most irrelevant to the user's actual question. Evidence volume is not evidence quality. V4.1 adds relevance gating (few, directly-supporting items; full trace expandable).

## 6. Offline E2E had 3 PARTIAL results, reported alongside "19/0/3"

The 3 PARTIALs (external network isolation, `/api/v1/agent/status` 404, console 404) are offline-mode expectations, but they were not failure-free runs. No PARTIAL may be counted as PASS in any acceptance summary.

## 7. Mobile acceptance was only a horizontal-overflow check

`scrollWidth − clientWidth === 0` at 390 px does not demonstrate usable touch targets, map operability, drawer behavior, or chart legibility. V4.1 adds 6-viewport real-browser screenshot review (1080p → 360px) with per-viewport visual defect fixes.

## 8. Eligibility cannot be self-certified

ForgeHacks requires the project to be "mainly built during the hackathon" with clear disclosure of added work. The scientific core, map, agent, and infrastructure predate the window. Our disclosure is honest and the window delta is real, but **final eligibility is the organizer's call**. Status wording used everywhere: *"Student eligibility satisfied; prior-work eligibility subject to organizer review."*

## 9. Stale production URL in materials — checked

All competition documents in `competition/forgehacks-2026/` referenced the V4 preview URL `https://forgehacks-v4.heatsafe-2030.pages.dev` (not the bare production URL). V4.1 re-audits every link against the **V4.1** preview once deployed. Production `heatsafe-2030.pages.dev` must appear only as "prior platform", never as the competition entry.

## 10. Preview shares the production Worker

True at V4.0: the branch deployment re-used project-level Function/binding → `HEATSAFE` → the **same frozen Worker** as production. Frontend isolation ≠ backend isolation. V4.1 rule applied: **no modification of the shared production Worker**. Instead, the competition branch ships its own Pages Function enhancement layer (branch-scoped snapshot — production `main` keeps the old Function), which routes intents correctly, renders bilingually, and refuses out-of-domain requests BEFORE falling back to the shared Worker's deterministic engine. Worker source is audited read-only.

## Fixed in V4.1 (this branch)

| Defect | Fix location |
|---|---|
| #2 mis-routing | intent guard in `functions/` (selected-grid explain wins over keyword query) |
| #3 locale | all guard-generated answers bilingual; query/action renderings localized in guard layer |
| #4 out-of-domain | explicit refusal with coverage statement (weather/forecast/real-time/safety) |
| #5 evidence quality | explain answers carry ≤10 directly-supporting evidence items |
| planner context | `context.planner {year, window, scenario}` passed structurally; planner questions answer from the frozen `occupational` contract |
| #1 provider honesty | `answer_mode:"DETERMINISTIC_FALLBACK"`, `provider:"deterministic"`, `model:"intent-guard-v2"` on guard answers; UI badge unchanged and truthful |
| #2#3#4 regression | `frontend/src/lib/agentGuard` unit-tested + live 24-case acceptance matrix against the deployed preview |

## Explicitly NOT done in V4.1 (blockers/deferrals)

- Real LLM provider: requires operator-provided key or Workers-AI enablement on the shared Worker (needs authorization). Deterministic engine remains, honestly labeled.
- 80-case Trust Benchmark: deferred per operator instruction ("竞赛版本冻结后继续执行"); a 24-case core matrix ships now.
- Weight sensitivity analysis for 0.40/0.25/0.20/0.15: weights are documented as a design choice in the QA contract; no robustness claim is made.
