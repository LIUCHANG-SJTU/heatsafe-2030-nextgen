from datetime import UTC, datetime

from app.models.landsat import SceneCandidate
from app.tools.landsat.selection import select_best_scene


def candidate(scene_id: str, valid: float, cloud: float, day: int) -> SceneCandidate:
    return SceneCandidate(
        scene_id=scene_id,
        product_id=scene_id,
        platform="landsat-9",
        acquisition_datetime=datetime(2026, 7, day, tzinfo=UTC),
        scene_cloud_cover=cloud,
        pilot_valid_fraction=valid,
        st_asset_available=True,
        qa_asset_available=True,
        st_asset_key="lwir11",
        qa_asset_key="qa_pixel",
    )


def test_scene_selection_aoi_quality_outranks_scene_cloud_cover() -> None:
    low_scene_cloud = candidate("low-cloud", 0.7, 2.0, 20)
    clearer_pilot = candidate("clearer-pilot", 0.95, 40.0, 10)
    assert select_best_scene([low_scene_cloud, clearer_pilot]).scene_id == "clearer-pilot"


def test_scene_selection_recency_breaks_quality_tie() -> None:
    old = candidate("old", 0.9, 5, 10)
    recent = candidate("recent", 0.9, 40, 20)
    assert select_best_scene([old, recent]).scene_id == "recent"

