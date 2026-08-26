from functools import lru_cache

from app.agent.orchestrator import HeatSafeOrchestrator
from app.config import settings


@lru_cache
def _get_orchestrator() -> HeatSafeOrchestrator:
    return HeatSafeOrchestrator(
        fixture_grid_path=settings.fixture_grid_path,
        provenance_path=settings.provenance_path,
        worldpop_artifact_path=settings.worldpop_artifact_path,
        landsat_artifact_path=settings.landsat_artifact_path,
        sentinel_artifact_path=settings.sentinel_artifact_path,
        era5_temporal_context_path=settings.era5_temporal_context_path,
        hazard_artifact_path=settings.hazard_artifact_path,
    )


async def get_orchestrator() -> HeatSafeOrchestrator:
    return _get_orchestrator()
