from pathlib import Path

import pytest

from app.config import PROJECT_DIR, settings
from app.models.landsat import LandsatArtifact
from app.tools.landsat import LandsatM2Pipeline, LandsatPaths


@pytest.mark.live_landsat
def test_live_landsat_pipeline_or_cached_artifact() -> None:
    pipeline = LandsatM2Pipeline(
        LandsatPaths(PROJECT_DIR),
        settings.landsat_stac_url,
        settings.landsat_collection,
        settings.landsat_search_start,
        settings.landsat_search_end,
        settings.landsat_max_scene_cloud_cover,
    )
    artifact = pipeline.run()
    validated = LandsatArtifact.model_validate(artifact)
    assert validated.data_mode == "REAL"
    assert len(validated.grids) == 100
    assert Path(settings.landsat_artifact_path).exists()

