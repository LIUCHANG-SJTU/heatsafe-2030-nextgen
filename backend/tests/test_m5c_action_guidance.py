from __future__ import annotations

from app.action.catalog import ACTION_CATALOG
from app.action.guidance import ACTION_GUIDANCE_REGISTRY, ACTION_GUIDANCE_VERSION


def test_all_catalog_guidance_ids_resolve() -> None:
    referenced = {guidance_id for entry in ACTION_CATALOG.values() for guidance_id in entry.guidance_ids}
    assert referenced
    assert referenced <= set(ACTION_GUIDANCE_REGISTRY)


def test_who_and_un_habitat_provenance_is_present() -> None:
    assert ACTION_GUIDANCE_VERSION == "M5C_ACTION_GUIDANCE_V1"
    organizations = {item.organization for item in ACTION_GUIDANCE_REGISTRY.values()}
    assert any("World Health Organization" in organization for organization in organizations)
    assert any("UN-Habitat" in organization for organization in organizations)
    for item in ACTION_GUIDANCE_REGISTRY.values():
        assert item.url.startswith("https://")
        assert item.section


def test_no_action_points_to_unknown_guidance() -> None:
    unknown = {
        guidance_id
        for entry in ACTION_CATALOG.values()
        for guidance_id in entry.guidance_ids
        if guidance_id not in ACTION_GUIDANCE_REGISTRY
    }
    assert unknown == set()
