from pathlib import Path

import pytest

from app.config import PROJECT_DIR, settings
from app.grid import build_pilot_grid
from app.tools.worldpop import (
    RequestBudget,
    WorldPopAPIBackend,
    WorldPopCache,
    WorldPopClient,
)


@pytest.mark.live_worldpop
def test_live_or_cached_worldpop_single_grid() -> None:
    """Explicit live marker; normal pytest deselects this test."""

    cache = WorldPopCache(PROJECT_DIR / "data/raw/worldpop/api")
    client = WorldPopClient(
        base_url=settings.worldpop_api_url,
        api_key=settings.worldpop_api_key,
        cache=cache,
        budget=RequestBudget(cache.manifests / "daily_budget.json", 900),
        poll_initial_seconds=settings.worldpop_poll_initial_seconds,
        poll_max_seconds=settings.worldpop_poll_max_seconds,
        task_timeout_seconds=settings.worldpop_task_timeout_seconds,
    )
    backend = WorldPopAPIBackend(
        client=client,
        provenance_dir=Path(PROJECT_DIR / "data/provenance/worldpop"),
    )
    population = backend.fetch_grid(build_pilot_grid().cells[0])
    assert population.data_mode == "REAL"
    assert population.population_total >= 0
    assert population.population_age_0_14 + population.population_age_65_plus <= population.population_total
