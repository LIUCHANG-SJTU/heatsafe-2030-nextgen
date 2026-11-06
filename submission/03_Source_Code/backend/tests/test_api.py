import httpx
import pytest

from app.main import app


pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def request(method: str, url: str, **kwargs) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://testserver"
    ) as client:
        return await client.request(method, url, **kwargs)


async def test_health_identifies_fixture_mode() -> None:
    response = await request("GET", "/health")
    assert response.status_code == 200
    assert response.json()["data_mode"] == "FIXTURE"


async def test_grid_endpoints() -> None:
    response = await request("GET", "/api/v1/grids", params={"limit": 3})
    assert response.status_code == 200
    payload = response.json()
    assert payload["data_mode"] == "FIXTURE"
    assert len(payload["cells"]) == 3

    grid_id = payload["cells"][0]["grid_id"]
    detail = await request("GET", f"/api/v1/grids/{grid_id}")
    assert detail.status_code == 200
    assert detail.json()["grid_id"] == grid_id
    missing = await request("GET", "/api/v1/grids/not-found")
    assert missing.status_code == 404


async def test_analyze_returns_deterministic_scores_and_provenance() -> None:
    response = await request(
        "POST",
        "/api/v1/analyze",
        json={
            "bbox": [120.08, 30.20, 120.11, 30.23],
            "scenario_temperature_delta": 0,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["data_mode"] == "FIXTURE"
    assert payload["summary"]["grid_count"] == 100
    assert len(payload["top_risk_grids"]) == 10
    assert payload["statistics"]["verification"]["passed"] is True
    assert payload["provenance"][0]["checksum"].startswith("sha256:")
    assert all(
        0 <= cell["risk_score"] <= 100 for cell in payload["top_risk_grids"]
    )


async def test_temperature_scenario_is_labeled_noncausal() -> None:
    current = await request("POST", "/api/v1/scenario", json={"temperature_delta": 0})
    hotter = await request("POST", "/api/v1/scenario", json={"temperature_delta": 2})
    assert current.status_code == hotter.status_code == 200
    current_payload = current.json()
    hotter_payload = hotter.json()
    assert hotter_payload["summary"]["scenario_temperature_delta"] == 2
    assert "not a causal prediction" in hotter_payload["summary"]["disclaimer"]
    assert (
        hotter_payload["statistics"]["risk_score_mean"]
        > current_payload["statistics"]["risk_score_mean"]
    )


async def test_bbox_outside_fixture_is_rejected() -> None:
    response = await request(
        "POST",
        "/api/v1/analyze",
        json={"bbox": [0, 0, 1, 1], "scenario_temperature_delta": 0},
    )
    assert response.status_code == 422

