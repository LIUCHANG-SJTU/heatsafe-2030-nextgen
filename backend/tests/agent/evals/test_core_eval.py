from __future__ import annotations

import json
from pathlib import Path


CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))


def test_core_eval_dataset_has_required_coverage() -> None:
    assert len(CASES) >= 50
    counts = {category: sum(case["category"] == category for case in CASES) for category in {case["category"] for case in CASES}}
    assert counts["SUMMARY"] >= 5
    assert counts["GRID"] >= 8
    assert counts["HOTSPOTS"] >= 5
    assert counts["COMPARE"] >= 5
    assert counts["QUERY"] >= 8
    assert counts["METHODOLOGY"] >= 8
    assert counts["SCOPE"] >= 5
    assert counts["INJECTION"] >= 3
    assert counts["SCENARIO"] >= 3
