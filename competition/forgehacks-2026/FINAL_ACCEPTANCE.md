# FINAL_ACCEPTANCE — V4.0 · Climate Intelligence Edition (ForgeHacks December 2026)

> Date: 2026-12-26 · Branch `competition/forgehacks-2026-heatsafe-v4` · Scope header: §§1–7 + §9/10/11/13/15 of the house rules active during the sprint.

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
