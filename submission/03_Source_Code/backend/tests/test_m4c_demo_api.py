from __future__ import annotations

import json
import math
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from app.main import app
from app.models.demo import DemoGrid


PROJECT = Path(__file__).resolve().parents[2]
ARTIFACT = PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json"

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def _get(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get(path)


async def test_demo_api_v1_summary() -> None:
    response = await _get("/api/v1/demo")
    assert response.status_code == 200
    payload = response.json()
    assert payload["api_version"] == "v1"
    assert payload["data_mode"] == "REAL"
    assert payload["risk_scope"] == "RELATIVE_WITHIN_DEMO_AOI"
    assert "grids" not in payload


async def test_demo_api_v1_grids_geojson() -> None:
    response = await _get("/api/v1/demo/grids")
    assert response.status_code == 200
    payload = response.json()
    assert payload["type"] == "FeatureCollection"
    assert len(payload["features"]) == 400
    water = next(feature for feature in payload["features"] if feature["properties"]["analysis_status"] == "NON_URBAN_WATER")
    assert water["properties"]["risk_score"] is None


async def test_demo_api_v1_grid_detail() -> None:
    artifact = json.loads(ARTIFACT.read_text())
    grid_id = artifact["grids"][0]["grid_id"]
    response = await _get(f"/api/v1/demo/grids/{grid_id}")
    assert response.status_code == 200
    payload = response.json()
    assert payload["grid_id"] == grid_id
    assert payload["methods"]["risk"] == "TRANSPARENT_WEIGHTED_RISK_HEURISTIC"
    assert payload["provenance"]["manifest"].endswith("demo_v1/manifest.json")


def test_demo_api_schema_extra_forbid() -> None:
    artifact = json.loads(ARTIFACT.read_text())
    with pytest.raises(ValidationError):
        DemoGrid(**artifact["grids"][0], unexpected_field=True)


def test_demo_api_no_nan() -> None:
    artifact = json.loads(ARTIFACT.read_text())

    def walk(value):
        if isinstance(value, float):
            assert math.isfinite(value)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(artifact)


def test_m4c_water_threshold_and_risk_null() -> None:
    artifact = json.loads(ARTIFACT.read_text())
    for grid in artifact["grids"]:
        if grid["water_fraction_grid"] >= 0.50:
            assert grid["analysis_status"] == "NON_URBAN_WATER"
            assert grid["risk_score"] is None


def test_m4c_hotspots_require_population() -> None:
    artifact = json.loads(ARTIFACT.read_text())
    for hotspot in artifact["summary"]["top_10_hotspots"]:
        assert hotspot["population_total"] >= 1
