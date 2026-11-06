from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from app.agent.orchestrator import HeatSafeOrchestrator
from app.config import settings
from app.dependencies import get_orchestrator
from app.grid import build_pilot_grid
from app.main import app
from app.models.api import AnalysisRequest, ScenarioRequest
from app.models.landsat import LandsatArtifact, LandsatGridTemperature
from app.models.sentinel2 import (
    AdaptiveCapacityProxy,
    SentinelGridVegetation,
    SentinelVegetationArtifact,
)
from app.tools.worldpop.models import WorldPopArtifact, WorldPopGridPopulation


def write_offline_worldpop(path: Path) -> None:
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


def write_offline_sentinel(path: Path) -> None:
    pilot = build_pilot_grid()
    acquired = datetime(2026, 7, 31, 2, 35, tzinfo=UTC)
    artifact = SentinelVegetationArtifact(
        pilot_name="offline pilot test",
        pilot_bbox_wgs84=pilot.bbox_wgs84,
        analysis_crs=pilot.projected_crs,
        collection="sentinel-2-l2a",
        scene_ids=["offline-sentinel-scene"],
        source_id="sentinel2:offline-test",
        grids=[
            SentinelGridVegetation(
                grid_id=cell.grid_id,
                scene_id="offline-sentinel-scene",
                platform="Sentinel-2C",
                acquisition_datetime=acquired,
                ndvi_mean=0.2 + index / 500,
                ndvi_median=0.2 + index / 500,
                ndvi_p25=0.1,
                ndvi_p75=0.5,
                green_fraction_grid=index / 99,
                green_fraction_land=index / 99,
                green_pixel_count=index,
                valid_land_pixel_count=99,
                valid_observation_pixel_count=100,
                total_analysis_pixel_count=100,
                valid_observation_fraction=1.0,
                valid_land_fraction=0.99,
                quality_flag="HIGH",
                source_id="sentinel2:offline-test",
                adaptive_capacity=AdaptiveCapacityProxy(score=index / 99),
            )
            for index, cell in enumerate(pilot.cells)
        ],
    )
    path.write_text(artifact.model_dump_json(indent=2), encoding="utf-8")


def write_offline_landsat(path: Path) -> None:
    pilot = build_pilot_grid()
    acquired = datetime(2026, 7, 31, 2, 31, tzinfo=UTC)
    artifact = LandsatArtifact(
        pilot_name="offline pilot test",
        pilot_bbox_wgs84=pilot.bbox_wgs84,
        collection="landsat-c2-l2",
        scene_id="offline-landsat-scene",
        product_id="offline-product",
        platform="landsat-9",
        acquisition_datetime=acquired,
        source_id="landsat:offline-test",
        grids=[
            LandsatGridTemperature(
                grid_id=cell.grid_id,
                scene_id="offline-landsat-scene",
                product_id="offline-product",
                platform="landsat-9",
                acquisition_datetime=acquired,
                land_surface_temperature_c=30 + index / 10,
                lst_mean_c=30 + index / 10,
                lst_median_c=30 + index / 10,
                lst_p90_c=31 + index / 10,
                lst_min_c=29 + index / 10,
                lst_max_c=32 + index / 10,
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


def build_m3a_orchestrator(tmp_path: Path) -> HeatSafeOrchestrator:
    worldpop_path = tmp_path / "worldpop.json"
    sentinel_path = tmp_path / "sentinel.json"
    write_offline_worldpop(worldpop_path)
    write_offline_sentinel(sentinel_path)
    return HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=worldpop_path,
        sentinel_artifact_path=sentinel_path,
    )


def test_m3a_component_modes_and_model_status(tmp_path: Path) -> None:
    response = build_m3a_orchestrator(tmp_path).analyze(
        AnalysisRequest(population_mode="real", vegetation_mode="real")
    )
    assert response.data_mode == "MIXED"
    assert response.model_status == "PRELIMINARY_HEURISTIC"
    assert response.component_modes.hazard == "FIXTURE"
    assert response.component_modes.exposure == "REAL"
    assert response.component_modes.vulnerability == "REAL"
    assert response.component_modes.adaptive_capacity == "REAL"
    assert response.component_modes.risk == "MIXED"
    cell = response.top_risk_grids[0]
    assert cell.vegetation.source_mode == "REAL"
    assert cell.adaptive_capacity.source_mode == "REAL"
    assert cell.adaptive_capacity.method == "VEGETATION_PROXY_HEURISTIC"
    assert cell.adaptive_capacity_score == pytest.approx(
        cell.adaptive_capacity.score
    )
    assert "fixture:sentinel-2-ndvi" not in cell.data_source_ids


def test_real_sentinel_mode_does_not_silently_fall_back(tmp_path: Path) -> None:
    worldpop_path = tmp_path / "worldpop.json"
    write_offline_worldpop(worldpop_path)
    orchestrator = HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=worldpop_path,
        sentinel_artifact_path=tmp_path / "missing.json",
    )
    with pytest.raises(ValueError, match="Sentinel REAL artifact is unavailable"):
        orchestrator.analyze(
            AnalysisRequest(population_mode="real", vegetation_mode="real")
        )


def test_all_real_sources_keep_adaptive_capacity_real(tmp_path: Path) -> None:
    orchestrator = build_m3a_orchestrator(tmp_path)
    landsat_path = tmp_path / "landsat.json"
    write_offline_landsat(landsat_path)
    orchestrator.landsat_artifact_path = landsat_path
    response = orchestrator.analyze(
        AnalysisRequest(
            population_mode="real",
            temperature_mode="real",
            vegetation_mode="real",
        )
    )
    assert response.component_modes.model_dump(mode="json") == {
        "hazard": "MIXED",
        "exposure": "REAL",
        "vulnerability": "REAL",
        "adaptive_capacity": "REAL",
        "risk": "MIXED",
        "population": "REAL",
        "spatial_heat": "REAL",
        "vegetation": "REAL",
        "temporal_heat": "FIXTURE",
    }
    assert response.top_risk_grids[0].surface_temperature.source_mode == "REAL"
    assert response.top_risk_grids[0].adaptive_capacity.source_mode == "REAL"


def test_scenario_request_forwards_vegetation_mode(tmp_path: Path) -> None:
    orchestrator = build_m3a_orchestrator(tmp_path)
    request = ScenarioRequest(
        temperature_delta=1,
        population_mode="real",
        vegetation_mode="real",
    )
    response = orchestrator.analyze(
        AnalysisRequest(
            scenario_temperature_delta=request.temperature_delta,
            population_mode=request.population_mode,
            vegetation_mode=request.vegetation_mode,
        )
    )
    assert response.component_modes.adaptive_capacity == "REAL"


@pytest.mark.anyio
async def test_api_returns_real_vegetation_and_proxy(
    tmp_path: Path, anyio_backend: str
) -> None:
    orchestrator = build_m3a_orchestrator(tmp_path)

    async def override() -> HeatSafeOrchestrator:
        return orchestrator

    app.dependency_overrides[get_orchestrator] = override
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            response = await client.post(
                "/api/v1/analyze",
                json={"population_mode": "real", "vegetation_mode": "real"},
            )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    payload = response.json()
    assert payload["data_mode"] == "MIXED"
    assert payload["model_status"] == "PRELIMINARY_HEURISTIC"
    assert payload["component_modes"]["adaptive_capacity"] == "REAL"
    cell = payload["top_risk_grids"][0]
    assert cell["vegetation"]["source_mode"] == "REAL"
    assert cell["adaptive_capacity"]["method"] == "VEGETATION_PROXY_HEURISTIC"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
