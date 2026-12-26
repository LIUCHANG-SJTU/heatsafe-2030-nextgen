from __future__ import annotations

import httpx
import pytest

from app.main import app
from app.services.demo_repository import DemoRepository
from app.config import settings


REPOSITORY = DemoRepository(settings.demo_artifact_path)


@pytest.mark.anyio
async def test_grid_action_endpoint_returns_grounded_plan() -> None:
    grid_id = REPOSITORY.get_hotspots(1)[0]["grid_id"]
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get(f"/api/v1/actions/grid/{grid_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["grid_id"] == grid_id
    assert [card["priority_rank"] for card in body["action_cards"]] == [1, 2, 3]
    assert all(card["effect_estimate"] is None for card in body["action_cards"])
    assert all(
        ref["evidence_id"].startswith("E")
        for card in body["action_cards"]
        for ref in card["supporting_evidence"]
    )


@pytest.mark.anyio
async def test_invalid_and_water_grid_action_behavior_is_explicit() -> None:
    water = next(grid for grid in REPOSITORY.iter_grids() if grid["analysis_status"] == "NON_URBAN_WATER")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        unknown = await client.get("/api/v1/actions/grid/NOT-A-GRID")
        excluded = await client.get(f"/api/v1/actions/grid/{water['grid_id']}")
    assert unknown.status_code == 404
    assert excluded.status_code == 422
    assert "NON_URBAN_WATER" in excluded.json()["detail"]


@pytest.mark.anyio
async def test_hotspot_action_overview_is_deterministic_and_has_no_effect_prediction() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/v1/actions/hotspots?limit=5")
    assert response.status_code == 200
    body = response.json()
    assert [item["hotspot_rank"] for item in body["items"]] == [1, 2, 3, 4, 5]
    assert all(item["effect_estimate"] is None for item in body["items"])
    assert "predicted_risk_after" not in response.text
