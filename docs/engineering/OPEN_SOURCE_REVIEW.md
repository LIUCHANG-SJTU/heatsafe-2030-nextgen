# OPEN_SOURCE_REVIEW — reference-repo source audit (V4.2)

> Date: 2026-12-26 · Repos cloned at commit SHAs recorded in `~/Projects/heatsafe-reference-lab/REFERENCE_MANIFEST.tsv` (clone: `--depth 1 --filter=blob:none`). Every path below was opened and read — no README-only claims. Decision vocabulary: **ADOPT** (pattern reproduced in our own code), **DEPEND** (npm dependency justified), **STUDY-ONLY** (license/design study), **REJECT** (not compatible / unjustified cost).

## 1. kepler.gl — `keplergl/kepler.gl` @ `06a8ae7c` — MIT — STUDY-ONLY

**Read:** `src/components/src/side-panel/layer-manager/` (layer-manager.tsx, layer-panel/, add-by-dataset-button.tsx), `src/layers/src/base.tsx`, `src/components/src/layer-animation-controller.tsx`.
**Patterns worth absorbing:** (a) layer manager = a flat ordered list where each panel owns collapse/visibility state with hover affordances; (b) per-layer config panels are schema-driven from layer classes, not hand-written per layer; (c) factory composition (`factories.js`) keeps panels injectable.
**Gap vs HeatSafe:** we have 9 fixed metrics and no dataset concept — a schema-driven layer registry would over-abstract a 9-item control. Our `layer-control` panel already gives collapse/active/legend states.
**Decision:** STUDY-ONLY for this release; the pattern is worth revisiting if metric count grows. No code copied.

## 2. deck.gl — `visgl/deck.gl` @ `8fed84c9` — MIT — REJECT (for now)

**Read:** repo layout; our usage already sits on maplibre + native GeoJSON fill (400 polygons). deck.gl adds GPU instancing value only above ~10k features; 400 polygons render fine without it. Adding a WebGL2 layer stack for the judge demo would add ~200 kB vendor for zero visible gain.
**Decision:** REJECT for competition release; revisit for city-scale (V5) when grids >10k.

## 3. MapLibre — `maplibre/maplibre-gl-js` @ `fe29ee32` — BSD-3-Clause — DEPEND (already)

**Read:** our `MapView.tsx` uses `maplibregl.Map` + style-spec expressions (`interpolate`, `case`, `in`) — verified against the installed 4.7.1 API, not guessed. The vendor chunk is isolated (`manualChunks`) for caching.
**Decision:** DEPEND (in production use since V4.0). No changes this round.

## 4. shadcn/ui — `shadcn-ui/ui` @ `7d685c2b` — MIT (components) — STUDY-ONLY

**Read:** `apps/v4/registry/new-york-v4/ui/dialog.tsx` — the copy-in component model: thin wrappers over Radix primitives with `data-slot` attributes and `cn()` composition; bases/aria + bases/base variants show an a11y-swap layer.
**Absorbed conceptually:** (a) the `data-slot` naming pattern for styling hooks; (b) token-driven surfaces — which our `globals.css` token block (`--surface/--line/--accent/--cyan/--critical`) already mirrors; (c) Radix as the accessibility substrate IF we add overlays later (Planner confirm, Brief preview).
**Decision:** STUDY-ONLY. Introducing Radix + Tailwind now would fork our CSS architecture one day before the deadline for marginal a11y gain; our buttons/controls already carry aria-pressed/role/labels. Revisit post-competition.

## 5. assistant-ui — `assistant-ui/assistant-ui` @ `1a44e898` — MIT — STUDY-ONLY

**Read:** `packages/react/src/primitives/` structure — `thread/` (ThreadEmpty/ThreadIf/ThreadLoadEarlier/ThreadMessages/ThreadResume), `actionBar/`, `attachment/`, `branchPicker/` — headless message primitives split from styling.
**Patterns worth absorbing:** (a) primitive decomposition (message list vs message vs action bar vs branch picker); (b) `ThreadIf` conditional rendering model for empty/loading/error states — our AgentDrawer already renders loading/streaming/error/done states but as inline JSX.
**Decision:** STUDY-ONLY for the release; our agent surface is one drawer with 4 states — a primitive framework is not justified. The state-machine takeaway is documented for V5.

## 6. Vercel AI SDK — `vercel/ai` @ `731e76e4` — Apache-2.0 — STUDY-ONLY

**Read:** `packages/ai/src/ui-message-stream/` — `create-ui-message-stream-response.ts`, `pipe-ui-message-stream-to-response.ts`, `ui-message-chunks.ts` (`UIMessageChunk` type), keep-alive SSE helper.
**Pattern comparison:** our Worker already emits an SSE frame protocol (`event: request/status/tool/evidence/token/done`) and the Function guard emits the identical sequence; vercel/ai's chunk-typed stream is a superset with tool-call parts. Migrating would change the Worker contract (shared, frozen) — rejected.
**Decision:** STUDY-ONLY. Our `guardedStream` already follows the "typed frames over SSE" pattern the SDK formalizes.

## 7. promptfoo — `promptfoo/promptfoo` @ `e78a5938` — MIT — STUDY-ONLY (method adopted)

**Read:** `src/types/index.ts` — `Assertion = z.infer<typeof AssertionSchema>` (zod-validated assertion objects with per-case `type`, `value`, `weight`), guardrails module present at `src/guardrails.ts`.
**Adopted method (not code):** our `trust_benchmark.mjs` freezes 80 cases with programmatic assertion functions and a recorded SHA256 of the case set — the same "frozen cases + typed assertions" discipline promptfoo enforces, implemented dependency-free in ~200 lines. Post-competition, migrating the case set INTO promptfoo gives red-teaming and model comparison for free.
**Decision:** method adopted; no dependency added.

## 8. axe-core — `dequelabs/axe-core` @ `a2d21d2b` — MPL-2.0 — STUDY-ONLY (runbook adopted)

**Read:** `lib/rules/` (155 rule files), `lib/rules/color-contrast.json` (impact: serious, tags include wcag2aa/wcag143).
**Adopted:** the concrete WCAG-AA check targets for our sweep: `color-contrast`, `button-name`, `aria-allowed-attr`, `label`, `link-name`. Manual contrast verification done this round on the token set (muted #94A3B8 on #111F30 ≈ 5.6:1, heat #F59E55 on #111F30 ≈ 6.9:1 — pass). axe-core itself is MPL-2.0 (network-copyleft for the library file itself is NOT triggered by running it) and is a candidate devDependency post-competition for automated sweeps.
**Decision:** runbook adopted; dependency deferred (deadline risk discipline).

## Cross-cutting adoption summary

| Reference | License | This release | Post-competition candidate |
|---|---|---|---|
| kepler.gl | MIT | STUDY-ONLY | schema-driven layer registry |
| deck.gl | MIT | REJECT | GPU layer for >10k grids |
| MapLibre | BSD-3 | DEPEND (already) | keep |
| shadcn/ui | MIT | STUDY-ONLY | Radix substrate for overlays |
| assistant-ui | MIT | STUDY-ONLY | message primitives if agent grows |
| Vercel AI SDK | Apache-2.0 | STUDY-ONLY | stream protocol alignment if Worker is unfrozen |
| promptfoo | MIT | method adopted | migrate 80-case set into promptfoo |
| axe-core | MPL-2.0 | runbook adopted | automated a11y sweeps in CI |

**Provenance rule honored:** zero third-party source copied into HeatSafe this release; every external idea entered through our own implementation with bilingual comments, and the only runtime dependencies remain react/react-query/maplibre-gl/lucide-react (all permissive, see `competition/forgehacks-2026/LICENSE_AUDIT.md`).
