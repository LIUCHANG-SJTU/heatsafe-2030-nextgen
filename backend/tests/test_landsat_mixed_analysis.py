from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from app.agent.orchestrator import HeatSafeOrchestrator
from app.config import settings
from app.dependencies import get_orchestrator
from app.grid import build_pilot_grid
from app.main import app
from app.models.api import AnalysisRequest
from app.models.landsat import LandsatArtifact, LandsatGridTemperature
from app.tools.worldpop.models import WorldPopArtifact, WorldPopGridPopulation


def write_offline_landsat_artifact(path: Path) -> None:
    pilot = build_pilot_grid()
    acquired = datetime(2026, 7, 31, 2, 30, tzinfo=UTC)
    artifact = LandsatArtifact(
        pilot_name="offline pilot test",
        pilot_bbox_wgs84=pilot.bbox_wgs84,
        collection="landsat-c2-l2",
        scene_id="offline-scene",
        product_id="offline-product",
        platform="landsat-9",
        acquisition_datetime=acquired,
        source_id="landsat:offline-test",
        grids=[
            LandsatGridTemperature(
                grid_id=cell.grid_id,
                scene_id="offline-scene",
                product_id="offline-product",
                platform="landsat-9",
                acquisition_datetime=acquired,
                land_surface_temperature_c=30 + index * 0.1,
                lst_mean_c=30 + index * 0.1,
                lst_median_c=30 + index * 0.1,
                lst_p90_c=31 + index * 0.1,
                lst_min_c=29 + index * 0.1,
                lst_max_c=32 + index * 0.1,
                valid_pixel_count=64,
                total_pixel_count=70,
                valid_pixel_fraction=64 / 70,
                quality_flag="HIGH",
                source_id="landsat:offline-test",
            )
            for index, cell in enumerate(pilot.cells)
        ],
    )
    path.write_text(artifact.model_dump_json(indent=2), encoding="utf-8")


def write_offline_worldpop_artifact(path: Path) -> None:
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
                population_age_0_14=15,
                population_age_65_plus=12,
                data_source="Offline test only",
                source_id=f"worldpop:offline:{cell.grid_id}",
                task_id=f"offline-{index}",
                request_hash=f"{index:064x}",
                raw_response_path="offline-test-only",
            )
            for index, cell in enumerate(pilot.cells)
        ],
    )
    path.write_text(artifact.model_dump_json(indent=2), encoding="utf-8")


def test_m2_component_modes_and_analysis_remain_mixed(tmp_path) -> None:
    landsat_path = tmp_path / "landsat.json"
    worldpop_path = tmp_path / "worldpop.json"
    write_offline_landsat_artifact(landsat_path)
    write_offline_worldpop_artifact(worldpop_path)
    orchestrator = HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        landsat_artifact_path=landsat_path,
        worldpop_artifact_path=worldpop_path,
    )
    response = orchestrator.analyze(
        AnalysisRequest(population_mode="real", temperature_mode="real")
    )
    assert response.data_mode == "MIXED"
    assert response.component_modes.hazard == "MIXED"
    assert response.component_modes.exposure == "REAL"
    assert response.component_modes.adaptive_capacity == "FIXTURE"
    assert response.component_modes.risk == "MIXED"
    assert response.top_risk_grids[0].surface_temperature.source_mode == "REAL"
    assert response.top_risk_grids[0].component_source_ids["surface_temperature"]
    assert "fixture:landsat-st" not in response.top_risk_grids[0].data_source_ids


def test_real_landsat_mode_does_not_silently_fall_back(tmp_path) -> None:
    worldpop_path = tmp_path / "worldpop.json"
    write_offline_worldpop_artifact(worldpop_path)
    orchestrator = HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=worldpop_path,
        landsat_artifact_path=tmp_path / "missing.json",
    )
    with pytest.raises(ValueError, match="Landsat REAL artifact is unavailable"):
        orchestrator.analyze(
            AnalysisRequest(population_mode="real", temperature_mode="real")
        )


@pytest.mark.anyio
async def test_api_returns_real_surface_temperature_component(
    tmp_path, anyio_backend
) -> None:
    landsat_path = tmp_path / "landsat.json"
    worldpop_path = tmp_path / "worldpop.json"
    write_offline_landsat_artifact(landsat_path)
    write_offline_worldpop_artifact(worldpop_path)
    orchestrator = HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        landsat_artifact_path=landsat_path,
        worldpop_artifact_path=worldpop_path,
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
                "/api/v1/analyze",
                json={"population_mode": "real", "temperature_mode": "real"},
            )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    payload = response.json()
    assert payload["data_mode"] == "MIXED"
    assert payload["component_modes"]["hazard"] == "MIXED"
    assert payload["top_risk_grids"][0]["surface_temperature"]["source_mode"] == "REAL"


@pytest.fixture
def anyio_backend():
    return "asyncio"
