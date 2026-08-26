import pytest

from app.config import PROJECT_DIR, settings
from app.tools.sentinel2.pipeline import SentinelM3APipeline, SentinelPaths


@pytest.mark.live_sentinel2
def test_live_sentinel_contract_and_cached_scene_selection() -> None:
    pipeline = SentinelM3APipeline(
        SentinelPaths(PROJECT_DIR),
        settings.sentinel_stac_url,
        settings.sentinel_collection,
    )
    items, scaling = pipeline.contract_probe()
    decision, _ = pipeline.select_scene(items)
    assert items
    assert scaling.scale > 0
    assert decision.selected_scene is not None
    assert decision.selected_scene.pilot_observation_valid_fraction >= 0.80
