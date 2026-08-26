from datetime import UTC, datetime

from app.tools.sentinel2.selection import (
    SentinelCandidate,
    choose_search_result,
    select_best_scene,
)


def candidate(scene: str, valid: float, cloud: float, day: int) -> SentinelCandidate:
    return SentinelCandidate(
        scene_id=scene,
        platform="Sentinel-2C",
        acquisition_datetime=datetime(2026, 7, day, tzinfo=UTC),
        scene_cloud_cover=cloud,
        pilot_observation_valid_fraction=valid,
        b04_available=True,
        b08_available=True,
        scl_available=True,
        days_from_landsat_scene=abs(day - 31),
    )


def test_aoi_quality_outranks_global_cloud_cover() -> None:
    a = candidate("global-clear", 0.60, 2, 30)
    b = candidate("pilot-clear", 0.95, 15, 25)
    assert select_best_scene([a, b]).scene_id == "pilot-clear"


def test_window_expansion_and_composite_trigger() -> None:
    initial_high = [candidate("initial", 0.9, 10, 30)]
    expanded_high = [candidate("expanded", 0.85, 15, 15)]
    assert choose_search_result(initial_high, expanded_high).window == "INITIAL"
    assert choose_search_result([], expanded_high).window == "EXPANDED"
    low = [candidate("low", 0.6, 1, 30)]
    result = choose_search_result(low, low)
    assert result.composite_required is True

