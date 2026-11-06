# M5D.1 End-to-End Bilingual UX + Competition UI Polish

## Decision

```text
M5D1_STATUS = PASS
I18N_FRONTEND = PASS
I18N_AGENT_BACKEND = PASS
ACTION_CARD_BILINGUAL = PASS
RISK_MAP_SCALE = PASS
LANGUAGE_PERSISTENCE = PASS
PROJECTOR_READABILITY = PASS
ACTION_INTELLIGENCE_VISIBILITY = PASS
SECRET_PACKAGING_HYGIENE = PASS

BACKEND_TESTS = 425/425 PASS
OFFLINE_AGENT_EVAL = 50/50 PASS
FRONTEND_TESTS = 29/29 PASS
FRONTEND_BUILD = PASS
SCIENCE_HASH_AUDIT = PASS
SECRET_AUDIT = PASS

MANUAL_ZH_SANITY = PASS
MANUAL_EN_SANITY = PASS
READY_FOR_M5D_FINAL_DEMO_POLISH = YES
```

M5B.6 history and all frozen science semantics remain unchanged. No benchmark, risk formula, action priority, Demo AOI, water rule, or intervention-effect model was changed.

## Audit Findings

- Visible frontend copy was previously distributed across navigation, map, selected-grid diagnostics, Action Cards, Agent UI, Evidence UI, states, tooltips, and accessibility attributes.
- Deterministic Agent renderers, fallback responses, guards, SSE status events, and finalizer scope labels were Chinese-first.
- Action Cards had bilingual titles/actions but lacked English why/limitation fields and bilingual guidance metadata.
- `risk_score` incorrectly shared a normalized 0-1 display domain despite being a 0-100 score.
- Action Intelligence sat below tall diagnostic content, important labels were too small for projection, and long Agent answers could overflow horizontally.
- The local `backend/.env` is untracked. Its value was never printed or deleted.

## Architecture

The frontend now uses a typed, local two-locale subsystem under `frontend/src/i18n/`. `zh-CN` is the default, the selected locale is persisted as `heatsafe-locale`, and `<html lang>` updates immediately. Locale-aware formatters and display-label maps keep scientific identifiers invariant.

`AgentUIContext.locale` carries the trusted locale through query and SSE requests. A backend localization module supplies guard/status text and trusted provider language instructions. Deterministic renderers, fallback, finalizer, Action data, and SSE output now support both locales without changing Evidence values or bindings.

## Visual Changes

- Heat Risk now uses a dedicated 0, 50, 70, 85, 100 sequential domain; excluded water remains muted blue-gray on every analytical layer.
- The legend now has a true gradient, numeric ticks, localized meaning, and an explicit excluded-water key.
- Selected-grid hierarchy is now Risk, primary contribution, key context, compact H/E/V/A, Actions, then collapsible technical details.
- Compact 2-by-2 H/E/V/A bars bring Priority 1 and its signal into the initial selected-panel view.
- Priority tiers, Top-3 hotspots, selected-hotspot feedback, typography, focus rings, 44 px controls, responsive rules, and reduced-motion behavior were refined without changing the scientific dashboard identity.
- Map popups use constructed DOM and `textContent`, not `setHTML`.

Compared with the pre-M5D interface, the map now reveals spatial risk variation instead of saturating red, action intelligence is visible without first reading quality metadata, secondary text survives projector viewing, and each locale presents one coherent language.

## Manual Sanity

- Chinese UI and Agent action request rendered Chinese Action priorities and Evidence.
- English UI had zero visible CJK characters in the browser audit and rendered English Action priorities and Evidence.
- The English and Chinese intervention-effect questions both returned localized `SCOPE_LIMITATION` responses with API validation `PASS`.
- Desktop and 390 px mobile browser audits had no horizontal page overflow. Priority 1 was visible in the selected-grid panel.

## Screenshots

- `reports/screenshots/m5d1_zh_desktop_overview.png`
- `reports/screenshots/m5d1_zh_selected_actions.png`
- `reports/screenshots/m5d1_en_desktop_overview.png`
- `reports/screenshots/m5d1_en_selected_actions.png`
- `reports/screenshots/m5d1_zh_agent_drawer.png`
- `reports/screenshots/m5d1_en_agent_drawer.png`
- `reports/screenshots/m5d1_en_mobile_selected.png`

## Packaging

`scripts/package_competition_source.sh` creates a source archive outside the repository and excludes all environment files, caches, virtual environments, dependencies, build output, nested archives, and large raw/manual raster inputs. The generated audit archive contained none of the prohibited paths. If a real `.env` was previously distributed outside a trusted local workflow, rotate the affected key.

## Remaining M5D Work

- Final competition demo choreography and presenter-path polish.
- Final projector and venue-device rehearsal.
- Optional Vite chunk splitting; the current bundle-size warning is non-blocking and does not affect M5D.1 correctness.

Do not start M6 automatically.
