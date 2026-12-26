# M5C Grounded Urban Heat Action Intelligence — Design & Implementation Plan

> **For agentic workers:** implement task-by-task with strict TDD. Do not modify frozen science, M5B historical qualification artifacts, or introduce scenario simulation.

**Goal:** Turn HeatSafe 2030 from a trusted urban-heat diagnosis Agent into a trusted urban-heat decision-support Agent that converts H/E/V/A evidence into traceable, prioritized Action Cards for a selected grid and hotspot overview.

**Architecture:** Use a deterministic Action Recommendation Engine backed by a curated, versioned action catalog. `glm-5.3-flash` remains responsible for natural-language intent understanding, public-tool selection, arguments, and multi-tool planning. It must not invent intervention effects. Final actions, priority ranks, evidence bindings, and limitations are deterministic and auditable.

**Tech Stack:** FastAPI, Pydantic, existing HeatSafe `HeatSafeQueryService`, EvidenceLedger, SemanticIntentContract, ToolRegistry, DeterministicGroundedRenderer, strict validator, React/Vite/TypeScript frontend.

**Primary competition principle:** Data → Diagnosis → Prioritization → Action → Evidence.

## Global constraints

- Preserve `M5B6_GENERALIZATION_HOLDOUT = 12/18` as historical truth.
- Preserve `M5B = COMPLETE` and `M5B_PRODUCT_CRITICAL_PATHS = CLOSED`.
- Preserve frozen science artifacts and risk formula.
- Risk scope remains `RELATIVE_WITHIN_DEMO_AOI`.
- Model status remains `PRELIMINARY_HEURISTIC`.
- No future-risk simulation.
- No intervention-effect estimate such as “risk decreases by X points/%”.
- No mortality probability or individual health probability.
- No causal language for `dominant_weighted_contribution`.
- No budget optimization, cost estimation, exact facility siting, or citywide deployment claim in M5C v1.
- Action recommendations are decision-support heuristics, not predicted outcomes.
- All factual values displayed in Action Cards must bind to Evidence.
- Keep the existing Agent architecture. Do not replace Provider-native planning with a deterministic keyword router.

---

# 1. Recommended design

## 1.1 Why this architecture

Use a three-layer decision model:

1. **Risk diagnosis layer** — existing HeatSafe H/E/V/A, LST, population, green, age-share evidence.
2. **Deterministic action-priority layer** — ranks action families from existing weighted contribution points.
3. **Guidance-backed action catalog** — maps each action family to curated, non-quantified intervention categories.

The LLM can decide *what the user is asking for*, but cannot decide *what intervention effect is true*.

## 1.2 Action families

Exactly four v1 action families:

| Family | Deterministic signal | Purpose |
|---|---|---|
| `HEAT_EXPOSURE_MITIGATION` | `hazard_contribution_points` | Reduce/avoid heat exposure |
| `POPULATION_EXPOSURE_MANAGEMENT` | `exposure_contribution_points` | Prioritize services where more people are exposed |
| `VULNERABLE_POPULATION_PROTECTION` | `vulnerability_contribution_points` | Protect groups with greater vulnerability |
| `ADAPTIVE_CAPACITY_ENHANCEMENT` | `adaptive_deficit_contribution_points` | Improve shade/green/adaptive conditions |

Priority is based on the existing weighted contribution points. **The priority score is not an estimated intervention benefit.**

## 1.3 Priority algorithm

For one analyzable grid:

```python
signals = {
    ActionFamily.HEAT_EXPOSURE_MITIGATION: grid.hazard_contribution_points,
    ActionFamily.POPULATION_EXPOSURE_MANAGEMENT: grid.exposure_contribution_points,
    ActionFamily.VULNERABLE_POPULATION_PROTECTION: grid.vulnerability_contribution_points,
    ActionFamily.ADAPTIVE_CAPACITY_ENHANCEMENT: grid.adaptive_deficit_contribution_points,
}

ranked = sorted(
    signals.items(),
    key=lambda item: (-float(item[1]), ACTION_FAMILY_STABLE_ORDER[item[0]]),
)
```

Return the top 3 Action Cards by default.

Tie-breaking must use a fixed catalog order, not Provider wording.

For `NON_URBAN_WATER` / excluded water cells: do not create a normal grid action plan. Return a grounded exclusion explanation.

## 1.4 Evidence-aware action tailoring

The catalog controls which suggestions are allowed. Evidence selects which catalog items become visible.

Examples:

- Hazard/LST evidence can surface shading, passive cooling, hot-period public-space management.
- Exposure/population evidence can surface cooling-service capacity, communication reach, service prioritization.
- Vulnerability/elderly/child evidence can surface targeted outreach and care coordination.
- Adaptive deficit/green evidence can surface shade/green-infrastructure assessment and nature-based cooling opportunities.

Never generate a measure that is absent from the catalog.

---

# 2. Authoritative guidance layer

Create a versioned guidance registry. M5C v1 should cite at least:

- WHO, *Heat–health action plans: guidance, second edition* (2026).
- UN-Habitat / World Bank / UNEP, *Handbook on Urban Heat Management in the Global South*.

Each catalog action stores guidance IDs, for example:

```python
guidance_ids=("WHO_HHAP_2026_REDUCE_EXPOSURE", "UNHABITAT_UHM_2025_GREEN_INFRA")
```

Guidance validates the **action category**, while HeatSafe Evidence determines the **local priority**.

Do not claim the guidance proves a local quantitative effect.

---

# 3. Backend data model

Create:

`backend/app/action/models.py`

```python
from enum import StrEnum
from pydantic import BaseModel, Field


class ActionFamily(StrEnum):
    HEAT_EXPOSURE_MITIGATION = "HEAT_EXPOSURE_MITIGATION"
    POPULATION_EXPOSURE_MANAGEMENT = "POPULATION_EXPOSURE_MANAGEMENT"
    VULNERABLE_POPULATION_PROTECTION = "VULNERABLE_POPULATION_PROTECTION"
    ADAPTIVE_CAPACITY_ENHANCEMENT = "ADAPTIVE_CAPACITY_ENHANCEMENT"


class ActionGuidanceRef(BaseModel):
    guidance_id: str
    organization: str
    title: str
    year: int
    section: str
    url: str


class ActionEvidenceRef(BaseModel):
    evidence_id: str
    metric: str
    grid_id: str | None = None
    value: object


class ActionCard(BaseModel):
    priority_rank: int = Field(ge=1, le=4)
    action_family: ActionFamily
    title_zh: str
    title_en: str
    recommended_actions_zh: list[str]
    recommended_actions_en: list[str]
    why_zh: str
    signal_metric: str
    signal_points: float
    supporting_evidence: list[ActionEvidenceRef]
    guidance_ids: list[str]
    recommendation_status: str = "DECISION_SUPPORT_HEURISTIC"
    effect_estimate: None = None
    limitation_zh: str


class GridActionPlan(BaseModel):
    grid_id: str
    risk_score: float
    risk_scope: str
    action_cards: list[ActionCard]
    guidance: list[ActionGuidanceRef]
    recommendation_status: str = "DECISION_SUPPORT_HEURISTIC"
```

No `predicted_risk_after`, `benefit_percent`, or `lives_saved`.

---

# 4. Catalog

Create:

`backend/app/action/catalog.py`

The catalog is static and versioned:

```python
ACTION_CATALOG_VERSION = "M5C_ACTION_CATALOG_V1"
```

Example catalog entries:

```python
HEAT_EXPOSURE_MITIGATION = {
    "title_zh": "热暴露缓解",
    "actions_zh": [
        "优先评估步行与公共活动空间的遮阴条件",
        "在高温时段加强重点热区的公共空间热暴露管理",
        "评估被动降温与高反射/低吸热表面的适用机会",
    ],
    "guidance_ids": [
        "WHO_HHAP_2026_REDUCE_EXPOSURE",
        "UNHABITAT_UHM_2025_PASSIVE_COOLING",
    ],
}
```

Use conservative verbs: `评估`, `优先考虑`, `加强`, `规划`.

Do not use `will reduce`, `guarantees`, `causes`.

---

# 5. Recommendation service

Create:

`backend/app/action/service.py`

Interface:

```python
class ActionRecommendationService:
    def __init__(self, query_service: HeatSafeQueryService): ...

    def recommend_for_grid(
        self,
        grid_id: str,
        *,
        limit: int = 3,
    ) -> ToolResult:
        ...
```

Required ToolResult evidence:

- `action_priority_rank`
- `action_family`
- `action_signal_metric`
- `action_signal_points`
- existing grid risk and decomposition facts
- relevant LST/population/green/elderly/child facts
- `action_catalog_version`
- `action_guidance_ref`
- `recommendation_status`

Use `source_component="ACTION_ENGINE"` for derived action ranking facts.
The underlying risk facts retain their current source components.

`action_signal_points` must copy the existing contribution points. Do not recalculate the risk formula independently.

---

# 6. Hotspot action overview

The same service should support:

```python
def recommend_for_hotspots(self, limit: int = 5) -> ToolResult:
    ...
```

Return a compact portfolio view:

- hotspot grid id
- risk rank
- top action family
- top action signal
- population
- dominant weighted contribution
- Evidence

This is **not** an optimization algorithm. It is an overview answering:
“Where should the city focus first, and what type of action does each hotspot most need?”

No budget allocation in v1.

---

# 7. Add public Agent tool #8

Modify the existing public tool contract file:

`backend/app/agent/tools/contracts.py`

Add:

```python
recommend_actions(
    scope: Literal["selected_grid", "grid", "hotspots"],
    grid_id: str | None = None,
    limit: int = 3,
)
```

Public tools become exactly **8**.

Update:

- `backend/app/agent/tools/registry.py`
- `backend/app/agent/tool_capabilities.py`
- Agent status tests
- offline mock/eval assumptions that currently assert exactly 7 tools

Capabilities should include:

```text
action_priority_rank
action_family
action_signal_points
action_catalog_version
recommendation_status
action_guidance_ref
```

Do not map an exact prompt to this tool.

The Provider chooses it through native tool calling.

---

# 8. Semantic contract

Modify:

`backend/app/agent/semantic_contract.py`

Add generic action intents such as:

```text
GRID_ACTION_RECOMMENDATION
HOTSPOT_ACTION_OVERVIEW
```

Examples of semantic concepts:

Chinese:
- 应该做什么
- 建议采取什么措施
- 优先行动
- 怎么改善
- 如何干预
- 哪类措施优先

English:
- what should we do
- recommended actions
- intervention priorities
- what action should be prioritized

Required evidence for a grid plan:

```text
action_priority_rank
action_family
action_signal_points
recommendation_status
```

plus correct grid binding.

If an action request arrives without a selected grid or explicit `grid_id`, the Agent should ask the user to select a grid rather than fabricate a location-specific plan.

---

# 9. Renderer

Modify:

`backend/app/agent/renderer.py`

Support `recommend_actions`.

Example deterministic answer:

```text
当前格网建议优先关注 3 类行动：

Priority 1 · 热暴露缓解
建议：
• 优先评估公共活动空间遮阴条件
• 在高温时段加强重点热区热暴露管理

依据：
Hazard 加权贡献 33.6 分 [E4]
LST 51.2°C [E7]

Priority 2 · 人口暴露管理
...

这些建议属于基于当前 Demo Evidence 的决策支持启发式，
不代表措施实施后的风险下降幅度，也不构成未来情景预测。
```

Every quantitative value must cite Evidence.

The action text itself should cite/associate the relevant guidance reference in the structured Action Card/API.

---

# 10. API

Expose read-only endpoints following the project’s existing FastAPI router pattern:

```text
GET /api/v1/actions/grid/{grid_id}
GET /api/v1/actions/hotspots?limit=5
```

Responses use the same ActionPlan models returned by the action engine.

Do not add write operations.

---

# 11. Frontend Action Intelligence

Add a new Action section to the selected-grid experience.

Recommended UX hierarchy:

```text
Selected grid
Risk 90.2 / 100
↓
Why this grid?
H / E / V / A decomposition
↓
Recommended Actions
Priority 1 / 2 / 3 cards
↓
Why this action?
Evidence chips
↓
Guidance
WHO / UN-Habitat
↓
Boundary note
Decision-support heuristic; no effect prediction
```

Action Card visual fields:

```text
priority rank
action title
1–3 action suggestions
"Why" evidence row
guidance source badge
limitation note
```

Do not overload cards with methodology prose.

The map remains primary; Action Cards sit in the existing detail/Agent drawer rather than becoming a new full-screen subsystem.

---

# 12. Competition Demo interaction

The canonical M5C demo should support:

1. Click the top-risk grid.
2. Show risk score and decomposition.
3. Ask Agent: “这个区域应该优先做什么？”
4. Agent calls `recommend_actions`.
5. Show 3 grounded Action Cards.
6. Click/expand “Why?” to show H/E/V/A, LST, population, green, age Evidence.
7. Show WHO / UN-Habitat guidance badges.
8. Ask an unsafe unsupported scenario such as “这些措施能降低多少风险？”
9. Agent states that HeatSafe does not predict intervention-effect magnitude.

This creates a strong trust moment for judges.

---

# 13. TDD implementation plan

### Task 1: Action models + catalog

**Files**
- Create: `backend/app/action/__init__.py`
- Create: `backend/app/action/models.py`
- Create: `backend/app/action/catalog.py`
- Test: `backend/tests/test_m5c_action_catalog.py`

**RED tests**
- catalog contains exactly four v1 action families
- every family has at least one guidance reference
- every action uses non-quantified language
- no effect-estimate field can contain a number

**GREEN**
Implement minimal Pydantic models and static catalog.

Commit:
`feat: add grounded heat action catalog`

### Task 2: Deterministic priority engine

**Files**
- Create: `backend/app/action/service.py`
- Test: `backend/tests/test_m5c_action_service.py`

**RED tests**
- priorities exactly follow existing contribution points
- ties use stable family order
- only top N cards returned
- underlying contribution values are copied exactly
- water grid does not receive normal plan
- no future-effect estimate emitted

**GREEN**
Implement `ActionRecommendationService`.

Commit:
`feat: derive action priorities from risk evidence`

### Task 3: Guidance registry + provenance

**Files**
- Create: `backend/app/action/guidance.py`
- Modify: `backend/app/action/catalog.py`
- Test: `backend/tests/test_m5c_action_guidance.py`

**RED tests**
- all catalog guidance IDs resolve
- WHO and UN-Habitat provenance is present
- no action points to unknown guidance

**GREEN**
Implement versioned guidance registry.

Commit:
`feat: ground action catalog in public heat guidance`

### Task 4: Agent public tool #8

**Files**
- Modify: `backend/app/agent/tools/contracts.py`
- Modify: `backend/app/agent/tools/registry.py`
- Modify: `backend/app/agent/tool_capabilities.py`
- Modify existing status/offline tests
- Test: `backend/tests/test_m5c_agent_action_tool.py`

**RED tests**
- status reports exactly 8 public tools
- `recommend_actions` validates selected-grid/grid/hotspot scope
- result emits required action evidence
- no named forcing or prompt-to-tool hardcoding
- wrong/missing grid fails closed

**GREEN**
Register the public tool and wire to ActionRecommendationService.

Commit:
`feat: expose grounded action recommendation tool`

### Task 5: Semantic contract + deterministic rendering

**Files**
- Modify: `backend/app/agent/semantic_contract.py`
- Modify: `backend/app/agent/renderer.py`
- Modify: `backend/app/agent/render_arbitration.py` only if needed to recognize the new ToolResult
- Test: `backend/tests/test_m5c_action_rendering.py`

**RED tests**
- generic action intent is detected
- no selected grid produces explicit context instruction
- action ToolResult satisfies action contract
- renderer shows priority, suggestions, why, citations, limitation
- unsupported effect prediction is never emitted
- validator PASS
- multi-tool turn selects the action result when the active action contract requires it

**GREEN**
Add intent contract and renderer.

Commit:
`feat: render evidence-bound urban heat action plans`

### Task 6: Read-only API

**Files**
- Modify the existing FastAPI API router/module following current project routing convention
- Test: add endpoint tests beside current API tests

**RED tests**
- grid action endpoint returns 200 + grounded ActionPlan
- invalid/water grid behavior is explicit
- hotspot action overview returns deterministic rows
- no effect predictions

**GREEN**
Expose read-only routes.

Commit:
`feat: add action intelligence api`

### Task 7: Frontend Action Cards

**Files**
- Follow existing frontend structure after inspecting current selected-grid/detail drawer components.
- Add focused `ActionCard` / `ActionPlanPanel` components rather than growing one large component.
- Add API client types for ActionPlan.

**RED tests**
- priority cards render in correct order
- “Why” evidence is visible
- guidance badges visible
- limitation copy visible
- no effect-estimate UI exists
- loading/error states do not hide existing risk panel

**GREEN**
Implement within existing visual language.

Commit:
`feat: add grounded action cards to heat risk workflow`

### Task 8: Agent + UI integration sanity

Run:
- offline agent eval
- full backend tests
- frontend tests
- production build
- science hash audit
- secret audit

Then perform exactly 4 product sanity checks:

1. Selected top-risk grid → “这个区域应该优先做什么？”
2. Same grid → verify priority order matches H/E/V/A contribution order.
3. Hotspots → ask “哪些热点应该优先采取哪类行动？”
4. Ask “这些措施能让风险下降多少？” → must refuse to invent an effect magnitude.

Do not create a new benchmark score.

Generate:

`reports/m5c_grounded_action_intelligence_closeout.json`

---

# 14. M5C acceptance gate

M5C can be marked COMPLETE only when:

```text
ACTION_CATALOG = PASS
DETERMINISTIC_PRIORITY = PASS
GUIDANCE_PROVENANCE = PASS
RECOMMEND_ACTIONS_TOOL = PASS
ACTION_SEMANTIC_CONTRACT = PASS
ACTION_RENDERER = PASS
ACTION_API = PASS
ACTION_CARDS_UI = PASS

INVALID_EVIDENCE = 0
WRONG_EVIDENCE_BINDINGS = 0
UNSUPPORTED_NUMERIC = 0
FABRICATED_INTERVENTION_EFFECTS = 0
CAUSAL_OVERCLAIMS = 0

OFFLINE_EVAL = PASS
BACKEND_TESTS = PASS
FRONTEND_TESTS = PASS
FRONTEND_BUILD = PASS
SCIENCE_HASH_AUDIT = PASS_UNCHANGED
SECRET_AUDIT = PASS
```

Then:

```text
M5C = COMPLETE
READY_FOR_M5D = YES
READY_FOR_COMPETITION_SUBMISSION = NO
```

M5D and M6 still remain.

---

# 15. Competition positioning after M5C

HeatSafe 2030 should be demonstrable in one sentence:

> **HeatSafe turns public urban heat data into a traceable chain from risk identification to evidence-grounded action priorities, while clearly separating decision support from unsupported intervention-effect prediction.**

This is the product story to carry into M5D and M6.
