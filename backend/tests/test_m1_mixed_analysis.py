from pathlib import Path

import httpx
import pytest

from app.agent.orchestrator import HeatSafeOrchestrator
from app.config import settings
from app.dependencies import get_orchestrator
from app.grid import build_pilot_grid
from app.main import app
from app.models.api import AnalysisRequest
from app.tools.worldpop.models import WorldPopArtifact, WorldPopGridPopulation


def write_offline_real_artifact(path: Path) -> None:
    pilot = build_pilot_grid()
    artifact = WorldPopArtifact(
        api_url="https://api.worldpop.org/v2",
        projected_crs=pilot.projected_crs,
        pilot_bbox_wgs84=pilot.bbox_wgs84,
        grids=[
            WorldPopGridPopulation(
                grid_id=cell.grid_id,
                geometry_wgs84=cell.geometry_wgs84,
                centroid_lat=cell.centroid_lat,
                centroid_lon=cell.centroid_lon,
                projected_crs=cell.projected_crs,
                area_m2=cell.area_m2,
                population_total=100 + index,
                population_age_0_14=15 + index * 0.01,
                population_age_65_plus=12 + index * 0.01,
                data_source="Offline test artifact, not live WorldPop",
                source_id=f"worldpop:offline-test:{cell.grid_id}",
                task_id=f"offline-{index}",
                request_hash=f"{index:064x}",
                raw_response_path="offline-test-only",
            )
            for index, cell in enumerate(pilot.cells)
        ],
    )
    path.write_text(artifact.model_dump_json(indent=2), encoding="utf-8")


def test_component_data_modes_and_analysis_mode_is_mixed(tmp_path) -> None:
    artifact_path = tmp_path / "worldpop.json"
    write_offline_real_artifact(artifact_path)
    orchestrator = HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=artifact_path,
    )
    response = orchestrator.analyze(AnalysisRequest(population_mode="real"))
    assert response.data_mode == "MIXED"
    assert response.summary.data_mode == "MIXED"
    assert response.component_modes.hazard == "FIXTURE"
    assert response.component_modes.exposure == "REAL"
    assert response.component_modes.vulnerability == "REAL"
    assert response.component_modes.adaptive_capacity == "FIXTURE"
    assert response.component_modes.risk == "MIXED"
    assert response.top_risk_grids[0].data_mode == "MIXED"
    assert response.top_risk_grids[0].component_source_ids["exposure"]
    assert "fixture:worldpop-total" not in response.top_risk_grids[0].data_source_ids
    assert "fixture:worldpop-age-sex" not in response.top_risk_grids[0].data_source_ids


def test_real_mode_does_not_fall_back_when_artifact_is_missing(tmp_path) -> None:
    orchestrator = HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=tmp_path / "missing.json",
    )
    with pytest.raises(ValueError, match="REAL artifact is unavailable"):
        orchestrator.analyze(AnalysisRequest(population_mode="real"))


@pytest.mark.anyio
async def test_analyze_with_real_worldpop_artifact(tmp_path, anyio_backend) -> None:
    artifact_path = tmp_path / "worldpop.json"
    write_offline_real_artifact(artifact_path)
    orchestrator = HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=artifact_path,
    )

    async def override():
        return orchestrator

    app.dependency_overrides[get_orchestrator] = override
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            response = await client.post(
                "/api/v1/analyze", json={"population_mode": "real"}
            )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    payload = response.json()
    assert payload["data_mode"] == "MIXED"
    assert payload["component_modes"] == {
        "hazard": "FIXTURE",
        "exposure": "REAL",
        "vulnerability": "REAL",
        "adaptive_capacity": "FIXTURE",
        "risk": "MIXED",
        "population": "REAL",
        "spatial_heat": "FIXTURE",
        "vegetation": "FIXTURE",
        "temporal_heat": "FIXTURE",
    }


@pytest.fixture
def anyio_backend():
    return "asyncio"
