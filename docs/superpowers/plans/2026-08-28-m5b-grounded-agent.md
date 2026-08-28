# M5B Grounded Agent

1. Freeze M5A/API/science hashes and create a golden response snapshot.
2. Extract `DemoRepository` and `HeatSafeQueryService`; keep API v1 semantics identical.
3. Add seven typed read-only tools, an allowlisted query contract, and EvidenceFact output.
4. Add provider-neutral orchestration, scope guard, validator, deterministic fallback, status/query/SSE APIs.
5. Add React Agent drawer, SSE parser, selected-grid context, Evidence cards, and map highlighting.
6. Add offline eval coverage, full backend/frontend regressions, smoke checks, and a checkpoint commit.

M5B excludes scenario simulation, external web access, data mutation, persistence, accounts, and agent-to-agent orchestration.
