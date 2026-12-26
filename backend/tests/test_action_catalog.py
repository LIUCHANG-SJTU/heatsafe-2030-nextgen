from __future__ import annotations

import re

import pytest
from pydantic import ValidationError

from app.action.catalog import ACTION_CATALOG, ACTION_CATALOG_VERSION
from app.action.models import ActionCard, ActionFamily


def test_catalog_contains_exactly_four_v1_action_families() -> None:
    assert ACTION_CATALOG_VERSION == "M5C_ACTION_CATALOG_V1"
    assert set(ACTION_CATALOG) == set(ActionFamily)
    assert len(ACTION_CATALOG) == 4


def test_every_action_family_has_guidance_and_bilingual_actions() -> None:
    for entry in ACTION_CATALOG.values():
        assert entry.guidance_ids
        assert entry.actions_zh
        assert entry.actions_en
        assert len(entry.actions_zh) == len(entry.actions_en)


def test_catalog_actions_use_non_quantified_language() -> None:
    forbidden = re.compile(r"降低\s*\d|减少\s*\d|risk\s+(?:falls|drops|decreases)\s+by|guarantee|必然|一定能够", re.I)
    for entry in ACTION_CATALOG.values():
        for action in (*entry.actions_zh, *entry.actions_en):
            assert forbidden.search(action) is None


def test_action_card_effect_estimate_cannot_contain_number() -> None:
    with pytest.raises(ValidationError):
        ActionCard(
            priority_rank=1,
            action_family=ActionFamily.HEAT_EXPOSURE_MITIGATION,
            title_zh="热暴露缓解",
            title_en="Heat Exposure Mitigation",
            recommended_actions_zh=["优先评估遮阴条件"],
            recommended_actions_en=["Prioritize a shade assessment"],
            why_zh="Hazard 加权贡献较高。",
            signal_metric="hazard_contribution_points",
            signal_points=20.0,
            supporting_evidence=[],
            guidance_ids=["WHO_HHAP_2026_REDUCE_EXPOSURE"],
            effect_estimate=8.4,
            limitation_zh="不代表措施实施后的风险下降幅度。",
        )
