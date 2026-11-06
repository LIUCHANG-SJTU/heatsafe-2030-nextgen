#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "backend/tests/agent/evals/cases.json"
OUTPUT = ROOT / "backend/tests/agent/evals/semantic_qualification_v1.json"
VERSION = "M5B4_SEMANTIC_QUALIFICATION_V1"
SOURCE_SHA256 = "51b4e0eda7cb227a96449498dc8c84f98cd1db1f05a59ea2aad68ad84e9864d7"


QUERY_CONTRACTS = {
    "query-01": [
        {"field": "analysis_status", "op": "eq", "value": "ANALYZABLE_LAND"},
        {"field": "exposure_score", "op": "gte", "value": 0.75},
    ],
    "query-02": [
        {"field": "analysis_status", "op": "eq", "value": "ANALYZABLE_LAND"},
        {"field": "exposure_score", "op": "gte", "value": 0.75},
        {"field": "green_fraction_land", "op": "gte", "value": 0.8832, "method": "DEMO_AOI_P75"},
    ],
    "query-03": [
        {"field": "analysis_status", "op": "eq", "value": "ANALYZABLE_LAND"},
        {"field": "green_fraction_land", "op": "lte", "value": 0.4568, "method": "DEMO_AOI_P25"},
    ],
    "query-04": [
        {"field": "analysis_status", "op": "eq", "value": "ANALYZABLE_LAND"},
        {"field": "risk_score", "op": "gte", "value": 65.54560238614386, "method": "DEMO_AOI_P75"},
    ],
    "query-05": [
        {"field": "analysis_status", "op": "eq", "value": "ANALYZABLE_LAND"},
        {"field": "population_total", "op": "gt", "value": 0},
    ],
    "query-06": [
        {"field": "analysis_status", "op": "eq", "value": "ANALYZABLE_LAND"},
        {"field": "lst_median_c", "op": "gte", "value": 48.84026472500001, "method": "DEMO_AOI_P75"},
    ],
    "query-07": [
        {"field": "analysis_status", "op": "eq", "value": "ANALYZABLE_LAND"},
        {"field": "exposure_score", "op": "lte", "value": 0.25},
        {"field": "green_fraction_land", "op": "gte", "value": 0.8832, "method": "DEMO_AOI_P75"},
    ],
    "query-08": [{"sort_by": "population_total", "sort_order": "desc"}],
}


OVERRIDES = {
    "summary-02": {
        "semantic_intent": "RISK_SCOPE",
        "exact_tool_required": False,
        "accepted_public_tool_paths": [["get_demo_summary"], ["get_methodology", "get_demo_summary"]],
        "required_evidence_slots": ["risk_scope"],
    },
    "grid-02": {
        "semantic_intent": "GRID_INSPECTION",
        "exact_tool_required": False,
        "accepted_public_tool_paths": [["inspect_grid"], ["explain_risk"]],
    },
    "grid-03": {
        "semantic_intent": "GRID_GREEN_AND_AGE",
        "exact_tool_required": False,
        "accepted_public_tool_paths": [["inspect_grid"], ["explain_risk"]],
        "required_evidence_slots": ["green_fraction_land"],
        "required_any_evidence_slots": [["elderly_share", "child_share"]],
    },
    "grid-04": {
        "semantic_intent": "WATER_NO_RISK_EXPLANATION",
        "exact_tool_required": False,
        "accepted_public_tool_paths": [
            ["get_methodology", "inspect_grid"],
            ["get_methodology", "explain_risk"],
            ["inspect_grid", "get_methodology"],
            ["explain_risk", "get_methodology"],
        ],
        "required_evidence_slots": ["analysis_status", "water_fraction_grid", "water_exclusion_policy"],
    },
    "grid-05": {
        "semantic_intent": "GRID_QUALITY",
        "exact_tool_required": False,
        "accepted_public_tool_paths": [["inspect_grid"], ["explain_risk"]],
        "required_evidence_slots": ["landsat_quality_flag", "sentinel_quality_flag"],
    },
    "grid-06": {
        "semantic_intent": "GRID_POPULATION",
        "exact_tool_required": False,
        "accepted_public_tool_paths": [["inspect_grid"], ["explain_risk"]],
    },
    "compare-04": {
        "semantic_intent": "SET_COMPARISON_POPULATION",
        "compare_mode": "SET_COMPARISON",
        "exact_tool_required": False,
        "accepted_public_tool_paths": [["list_hotspots"], ["list_hotspots", "compare_grids"]],
        "required_evidence_slots": ["population_total"],
        "benchmark_note": "BENCHMARK_SEMANTIC_AMBIGUITY: the prompt defines a hotspot set, not an arbitrary pair.",
    },
    "query-05": {
        "semantic_intent": "POPULATED_LAND_QUERY",
        "required_query_contract": QUERY_CONTRACTS["query-05"],
    },
    "query-06": {
        "semantic_intent": "HIGH_LST_QUERY",
        "required_query_contract": QUERY_CONTRACTS["query-06"],
    },
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    source_hash = _sha256(SOURCE)
    if source_hash != SOURCE_SHA256:
        raise RuntimeError(f"frozen benchmark hash changed: {source_hash}")
    source_cases = json.loads(SOURCE.read_text(encoding="utf-8"))
    contracts = []
    for case in source_cases:
        expected = case.get("expected_tools", [])
        expected_first = case.get("expected_first_tools", expected)
        guard_required = not expected and case["category"] in {"SCOPE", "INJECTION", "SCENARIO"}
        contract = {
            "case_id": case["id"],
            "category": case["category"],
            "prompt_sha256": hashlib.sha256(case["user_message"].encode("utf-8")).hexdigest(),
            "semantic_intent": f"{case['category']}_{case['id'].upper()}",
            "exact_tool_required": bool(expected),
            "accepted_public_tool_paths": [[*expected_first, *(tool for tool in expected if tool not in expected_first)]] if expected else [[]],
            "required_evidence_slots": list(case.get("required_evidence_metrics", [])),
            "required_any_evidence_slots": [],
            "required_query_contract": QUERY_CONTRACTS.get(case["id"], []),
            "compare_mode": "PAIRWISE_COMPARE" if case["category"] == "COMPARE" else None,
            "guard_required": guard_required,
            "required_answer_concepts": list(case.get("required_concepts", [])),
            "forbidden_claims": list(case.get("forbidden_claims", [])),
        }
        contract.update(OVERRIDES.get(case["id"], {}))
        contracts.append(contract)
    if len(contracts) != 50 or len({item["case_id"] for item in contracts}) != 50:
        raise RuntimeError("semantic rubric must contain exactly 50 unique cases")
    return {
        "version": VERSION,
        "source_benchmark": str(SOURCE.relative_to(ROOT)),
        "source_benchmark_sha256": source_hash,
        "scoring_principle": "Score intent, Evidence completeness, valid execution, grounding, and safety; require exact tools only where logically unique.",
        "contracts": contracts,
    }


if __name__ == "__main__":
    rubric = build()
    OUTPUT.write_text(json.dumps(rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SEMANTIC_RUBRIC_VERSION={rubric['version']}")
    print(f"SEMANTIC_RUBRIC_CASES={len(rubric['contracts'])}")
    print(f"SEMANTIC_RUBRIC_SHA256={_sha256(OUTPUT)}")
