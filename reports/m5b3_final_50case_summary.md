# M5B.3 Final 50-Case Qualification

- Status: **FAIL**
- Model: `glm-5.3-flash` (`provider_default` thinking)
- Live evaluation: **44/50**
- Provider case success: **34/40 (85.0%)**
- First-attempt routing: **37/40 (92.5%)**
- Final required tool reached: **37/40 (92.5%)**
- Provider attempts / repairs / fallbacks: **57 / 1 / 3**
- User-visible grounding violations: **0**
- Security violations: **0**
- Latency P50 / P95 / max: **6808.00 / 32345.41 / 37559.92 ms**
- Completion tokens: **16346**

## Failed Cases

- `summary-02` (WRONG_TOOL_ROUTING): Provider selected get_methodology instead of frozen expected get_demo_summary; required risk_scope evidence was absent.
- `grid-03` (WRONG_TOOL_ROUTING): Provider selected inspect_grid instead of frozen expected explain_risk. The response was grounded but failed the strict expected-tool contract.
- `grid-04` (WRONG_TOOL_ROUTING): Provider selected get_methodology instead of frozen expected explain_risk; required water_fraction_grid evidence was absent.
- `compare-04` (RENDERER_VALIDATION_FAILED): Provider reached list_hotspots then compare_grids, but the compare result did not contain exactly two grids; renderer rejected it and safe fallback was used.
- `query-05` (INVALID_TOOL_ARGUMENTS): Provider used non-queryable field population in QueryGridsInput; schema validation rejected the tool arguments.
- `query-06` (INVALID_TOOL_ARGUMENTS): Provider used non-queryable sort field land_surface_temperature in QueryGridsInput; schema validation rejected the tool arguments.

## Decision

`READY_FOR_COMPETITION_AGENT = NO`  
`READY_FOR_M5C = NO`

No case was retried and M5C was not started.
