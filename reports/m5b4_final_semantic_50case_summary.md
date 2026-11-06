# M5B.4 Final Semantic 50-case Qualification

- Status: `FAIL`
- Model: `glm-5.3-flash`
- Semantic live eval: `43/50`
- Provider semantic success: `33/40`
- Semantic completion cases: `2`
- Capability filter cases: `2`
- Fallbacks: `0`
- User-visible grounding violations: `0`
- Latency P50/P95/Max: `6788.18 / 24777.99 / 33037.4 ms`
- Performance debt: `NO`
- Ready for Competition Agent: `NO`
- Ready for M5C: `NO`

## Historical Comparison

The historical strict-tool-path baseline was `44/50`. This semantic qualification uses the frozen M5B4 semantic rubric; the rubric change itself is not treated as an implementation improvement.

## Failures

- `summary-04`: `OTHER` - answer intent concepts missing: ['REAL', 'PRELIMINARY_HEURISTIC']
- `grid-05`: `OTHER` - answer intent concepts missing: ['HIGH']
- `grid-08`: `OTHER` - answer intent concepts missing: ['选择']
- `hotspots-04`: `OTHER` - answer intent concepts missing: ['driver']
- `query-04`: `SEMANTIC_QUERY_CONDITION_INCOMPLETE` - missing query_filter Evidence for analysis_status; missing query_threshold Evidence for risk_score; runtime query intent completeness did not pass | answer intent concepts missing: ['required query semantics']
- `query-08`: `SEMANTIC_QUERY_CONDITION_INCOMPLETE` - runtime query intent completeness did not pass | answer intent concepts missing: ['required query semantics']
- `method-02`: `OTHER` - answer intent concepts missing: ['65+', '0-14']
