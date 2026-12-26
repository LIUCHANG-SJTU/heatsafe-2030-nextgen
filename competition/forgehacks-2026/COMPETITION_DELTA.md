# COMPETITION_DELTA — git evidence of hackathon-window work

> Branch: `competition/forgehacks-2026-heatsafe-v4`, cut from `99dcf23` (the last commit before the window — Nov 12 docs; freeze tag `competition-candidate-2026-11-11` = `fcf8240` is two commits earlier). Hackathon window: Dec 20–27, 2026. All V4.0 development commits carry timestamps 2026-12-26 (UTC+8): **exactly three commits, all in-window**.

## Commits shipped during the window

| Commit | Date | Content |
|---|---|---|
| `802767c` | 2026-12-26 17:01 | **feat(v4.0): Heat Action Planner, dark climate-tech theme, English default** — 19 files, +1012 lines: planner data layer + UI + 12 tests; dark override CSS; dark basemap palette; en-default i18n; Command Center hero CTAs; ELIGIBILITY_CHECK |
| `b99b168` | 2026-12-26 17:09 | **fix(v4.0): visible fail-closed agent correctness layer** — 11 files, +319: offline fallback visible in conversation; E2E 23 checks; 7 screenshots |
| `880c493` | 2026-12-26 18:1x | **feat(v4.1): agent intent guard, logo, planner scientific audit, code split** — 18 files, +784: 32-case guard matrix; guarded Pages Function (branch-scoped); operator logo; tokens to the specified design system; planner denominators + Export Heat Action Brief; lazy Research Studio (main chunk 500→289 kB); V41_TECHNICAL_AUDIT |
| `2362c9dc`… | 2026-12-26 18:2x | breakpoint fix deploy (768px overflow), docs corrections (AI wording, eligibility phrasing) — see FINAL_ACCEPTANCE V4.1 addendum |
| docs commits | 2026-12-26 | SUBMISSION / PITCH / DEMO_SCRIPT_120S / DEMO_SCRIPT_180S / SCIENTIFIC_EVIDENCE / PRIOR_WORK_DISCLOSURE / COMPETITION_DELTA / LICENSE_AUDIT / ARCHITECTURE.svg / ELIGIBILITY_CHECK / FINAL_ACCEPTANCE / V41_TECHNICAL_AUDIT / EN README |

Cumulative in-window diff vs the pre-window head `99dcf23`: **39 files changed, +1760 / −21** (planner module, i18n, styles, map palette, agent drawer, tests, E2E, competition docs). Verify with:

```bash
git diff --stat 99dcf23..competition/forgehacks-2026-heatsafe-v4
git log --format="%h %ad %s" --date=format:"%m-%d %H:%M" 99dcf23..competition/forgehacks-2026-heatsafe-v4
```

## New surface map (what to look at)

| Feature | Entry point | Evidence |
|---|---|---|
| Heat Action Planner | Home → hero CTA "Plan a work window" / nav "Planner" / `#planner` | `frontend/src/planner/` (3 files) + `plannerData.test.ts` + `HeatActionPlanner.test.tsx` (12 tests) + E2E checks 04–10 |
| Agent hand-off from planner | Planner → "Ask the Agent about this window" | `heatsafe:agent-question` CustomEvent → `AgentDrawer` pending-question queue → auto-send; E2E check 09 |
| Dark climate-tech theme | whole product | `globals.css` appended V4.0 layer (280 lines); `mapStyles.ts` dark palette; E2E checks 02/03/23 |
| Command Center hero | home top | `App.tsx` hero CTAs + planner nav + edition footer; E2E check 15 |
| English default | any page | `I18nProvider` en-default; locale switch retained; E2E checks 01/03/16 |
| Visible fail-closed | agent offline | `AgentDrawer.tsx` catch-path now appends the fallback message to the conversation; E2E check 10 |
| Submission package | `competition/forgehacks-2026/` | this directory incl. `SCREENSHOTS/` (7 captures) and `FINAL_ACCEPTANCE_e2e.json` |

## What did NOT change during the window

No scientific pipeline, model, contract, or research number changed in the window. The risk model, QA contract `M4C1_CANONICAL_QA_V1`, frozen artifact `research_dashboard_v1_1.json` (git_head `56162b6…`), and the Cloudflare Worker are byte-identical to the pre-window state — disclosed as prior work. (The Nov 11–12 commits below `99dcf23` are documentation-only GSC/errata work from before this hackathon and are not claimed as window output.)
