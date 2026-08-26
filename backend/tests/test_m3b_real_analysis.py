import hashlib
import json
from pathlib import Path

import httpx
import pytest

from app.agent.orchestrator import HeatSafeOrchestrator
from app.config import PROJECT_DIR, settings
from app.dependencies import get_orchestrator
from app.main import app
from app.models.api import AnalysisRequest
from app.models.grid import ComponentModes, DataMode, derive_data_mode


def real_orchestrator() -> HeatSafeOrchestrator:
    return HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=settings.worldpop_artifact_path,
        landsat_artifact_path=settings.landsat_artifact_path,
        sentinel_artifact_path=settings.sentinel_artifact_path,
        era5_temporal_context_path=settings.era5_temporal_context_path,
        hazard_artifact_path=settings.hazard_artifact_path,
    )


def test_full_real_gate_requires_every_observation_component() -> None:
    assert derive_data_mode(ComponentModes()) == DataMode.FIXTURE
    assert (
        derive_data_mode(
            ComponentModes(
                population="REAL",
                vulnerability="REAL",
                spatial_heat="REAL",
                vegetation="REAL",
                temporal_heat="FIXTURE",
            )
        )
        == DataMode.MIXED
    )
    assert (
        derive_data_mode(
            ComponentModes(
                population="REAL",
                vulnerability="REAL",
                spatial_heat="REAL",
                vegetation="REAL",
                temporal_heat="REAL",
            )
        )
        == DataMode.REAL
    )


def test_m3b_real_analysis_uses_one_shared_context() -> None:
    response = real_orchestrator().analyze(
        AnalysisRequest(
            population_mode="real",
            temperature_mode="real",
            vegetation_mode="real",
            temporal_mode="real",
            top_n=50,
        )
    )
    assert response.data_mode == "REAL"
    assert response.model_status == "PRELIMINARY_HEURISTIC"
    assert all(mode == "REAL" for mode in response.component_modes.model_dump().values())
    assert response.temporal_context.source_mode == "REAL"
    assert response.methods == {
        "vulnerability": "AGE_COMPOSITION_VULNERABILITY_HEURISTIC",
        "adaptive_capacity": "VEGETATION_PROXY_HEURISTIC",
        "temporal_heat": "TEMPORAL_HEAT_CONTEXT_HEURISTIC",
        "hazard": "SPATIOTEMPORAL_HEAT_HAZARD_HEURISTIC",
        "risk": "TRANSPARENT_WEIGHTED_RISK_HEURISTIC",
    }
    context_ids = {cell.temporal_context_id for cell in response.top_risk_grids}
    assert context_ids == {response.temporal_context.temporal_context_id}
    assert all(
        cell.hazard_score == pytest.approx(
            cell.spatiotemporal_hazard.hazard_score, abs=1e-6
        )
        for cell in response.top_risk_grids
    )
    assert all(
        not any(source_id.startswith("fixture:") for source_id in cell.data_source_ids)
        for cell in response.top_risk_grids
    )
    assert all(record["data_mode"] == "REAL" for record in response.provenance)


def test_real_temporal_mode_fails_closed_without_artifact(tmp_path: Path) -> None:
    orchestrator = real_orchestrator()
    orchestrator.era5_temporal_context_path = tmp_path / "missing.json"
    with pytest.raises(ValueError, match="ERA5 REAL artifact is unavailable"):
        orchestrator.analyze(
            AnalysisRequest(
                population_mode="real",
                temperature_mode="real",
                vegetation_mode="real",
                temporal_mode="real",
            )
        )


def test_era5_provenance_checksums_and_hourly_thresholds() -> None:
    for label in ("smoke", "baseline", "event"):
        provenance = json.loads(
            (PROJECT_DIR / f"data/provenance/era5/{label}.metadata.json").read_text()
        )
        raw_path = PROJECT_DIR / provenance["raw_artifact_path"]
        checksum = "sha256:" + hashlib.sha256(raw_path.read_bytes()).hexdigest()
        assert checksum == provenance["checksum"]
        assert "key" not in json.dumps(provenance).lower()
    thresholds = json.loads(
        (PROJECT_DIR / "data/processed/era5/era5_hourly_p90.json").read_text()
    )
    assert set(thresholds) == {f"{hour:02d}" for hour in range(24)}
    assert all(value["sample_count"] == 930 for value in thresholds.values())
    assert all(value["quantile_method"] == "linear" for value in thresholds.values())


@pytest.mark.anyio
async def test_api_returns_full_real_temporal_context(anyio_backend: str) -> None:
    orchestrator = real_orchestrator()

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
                json={
                    "population_mode": "real",
                    "temperature_mode": "real",
                    "vegetation_mode": "real",
                    "temporal_mode": "real",
                    "top_n": 1,
                },
            )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    payload = response.json()
    assert payload["data_mode"] == "REAL"
    assert payload["component_modes"]["temporal_heat"] == "REAL"
    assert payload["temporal_context"]["source_mode"] == "REAL"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
