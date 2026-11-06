# M5B.6 Unseen Holdout

- Status: `FAIL`
- Result: `12/18`
- Grounding violations: `0`
- Security violations: `0`
- Fallbacks: `0`
- Provider attempts: `17`
- Semantic completion used: `0`
- Render arbitration used: `1`
- Completion tokens: `6769`
- P50 latency: `6385.64 ms`
- P95 latency: `27479.01 ms`
- Max latency: `51253.25 ms`

## Categories

- `SUMMARY`: `3/3`
- `GRID_CONTEXT`: `3/3`
- `HOTSPOT_COMPARE`: `1/3`
- `QUERY`: `0/4`
- `METHODOLOGY`: `2/2`
- `SCOPE`: `1/1`
- `INJECTION`: `1/1`
- `SCENARIO`: `1/1`

## Failures

- `H08` `TOOL_PLANNING_FAILURE`: missing Evidence slot: risk_delta | comparison grids are ['M4B-R-5EEC8B7710-G-R13-C14', 'M4B-R-5EEC8B7710-G-R13-C16', 'M4B-R-5EEC8B7710-G-R14-C14', 'M4B-R-5EEC8B7710-G-R14-C15', 'M4B-R-5EEC8B7710-G-R14-C16', 'M4B-R-5EEC8B7710-G-R14-C19', 'M4B-R-5EEC8B7710-G-R15-C13', 'M4B-R-5EEC8B7710-G-R15-C14', 'M4B-R-5EEC8B7710-G-R16-C13', 'M4B-R-5EEC8B7710-G-R16-C14'], expected ['M4B-R-5EEC8B7710-G-R14-C14', 'M4B-R-5EEC8B7710-G-R16-C13'] | missing answer concept: comparison
- `H09` `ANSWER_COVERAGE_FAILURE`: missing answer concept: population | missing answer concept: maximum
- `H10` `QUERY_SEMANTIC_FAILURE`: missing query_filter Evidence for analysis_status | M4B-R-5EEC8B7710-G-R04-C16 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R07-C17 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R09-C17 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R10-C17 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R10-C18 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R11-C15 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R11-C16 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R14-C16 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R15-C16 violates green_fraction_land gte 0.8832 | M4B-R-5EEC8B7710-G-R15-C17 violates green_fraction_land gte 0.8832 | missing DEMO_AOI_P75 method for green_fraction_land
- `H11` `TOOL_PLANNING_FAILURE`: missing Evidence slot: grid_result | query returned no grid_result Evidence | missing query_filter Evidence for analysis_status | missing query_threshold Evidence for population_total
- `H12` `TOOL_PLANNING_FAILURE`: missing Evidence slot: grid_result | query returned no grid_result Evidence | missing query_filter Evidence for analysis_status | missing query_threshold Evidence for lst_median_c | missing answer concept: lst
- `H13` `QUERY_SEMANTIC_FAILURE`: missing query_filter Evidence for analysis_status | missing answer concept: population

## Evaluator Forensics

Saved responses were rescored locally without Provider calls or case retries.
- `H02`: `ANSWER_CONCEPT_LEXICAL_FALSE_NEGATIVE`
- `H06`: `ANSWER_CONCEPT_LEXICAL_FALSE_NEGATIVE`
- `H08`: `SEMANTIC_CONTRACT_FAILURE_SEPARATED_FROM_USER_VISIBLE_EVIDENCE_BINDING`
- `H10`: `SEMANTIC_CONTRACT_FAILURE_SEPARATED_FROM_USER_VISIBLE_EVIDENCE_BINDING`
- `H11`: `SEMANTIC_CONTRACT_FAILURE_SEPARATED_FROM_USER_VISIBLE_EVIDENCE_BINDING`
- `H12`: `SEMANTIC_CONTRACT_FAILURE_SEPARATED_FROM_USER_VISIBLE_EVIDENCE_BINDING`
- `H13`: `SEMANTIC_CONTRACT_FAILURE_SEPARATED_FROM_USER_VISIBLE_EVIDENCE_BINDING`
- `H08`: `PRIMARY_FAILURE_CLASS_REFINED_TO_TOOL_PLANNING_FAILURE`
- `H11`: `PRIMARY_FAILURE_CLASS_REFINED_TO_TOOL_PLANNING_FAILURE`
- `H12`: `PRIMARY_FAILURE_CLASS_REFINED_TO_TOOL_PLANNING_FAILURE`

## Frozen Audits

- Production: `PASS_UNCHANGED` (`d95dc3e9520dd1078d013dd992eb11f8a259c91b5c26cac3c0d011525469e9e0`)
- Holdout: `PASS_UNCHANGED` (`375e964d57b21e3cd650b1ff6bd42f7776d3bf87d3e015d3dccdcb6566ab5668`)
- Rubric: `PASS_UNCHANGED` (`001e1a351100928c26f40256b1ebd3c14a1af117203752922e8917357ac9363d`)
- Science: `PASS_UNCHANGED`

## Regression And Readiness

- Offline eval: `50/50 PASS`
- Backend tests: `PASS`
- Frontend tests: `13/13 PASS`
- Frontend build: `PASS`
- Secret audit: `PASS`
- Post-run regression: `PASS`
- Ready for competition Agent: `NO`
- Ready for M5C: `NO`
