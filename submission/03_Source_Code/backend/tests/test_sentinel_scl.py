import numpy as np
from affine import Affine
from rasterio.enums import Resampling

from app.tools.sentinel2.alignment import align_array
from app.tools.sentinel2.scl import observation_valid_mask, vegetation_land_mask


def test_scl_nearest_resampling_does_not_create_classes() -> None:
    source = np.array([[4, 5], [6, 9]], dtype=np.uint8)
    aligned = align_array(
        source,
        source_transform=Affine.translation(0, 40) * Affine.scale(20, -20),
        source_crs="EPSG:32651",
        target_shape=(4, 4),
        target_transform=Affine.translation(0, 40) * Affine.scale(10, -10),
        target_crs="EPSG:32651",
        resampling=Resampling.nearest,
        source_nodata=0,
        target_nodata=0,
    )
    assert set(np.unique(aligned)).issubset(set(np.unique(source)))


def test_dual_masks_keep_water_only_for_observation() -> None:
    # Official SCL: vegetation=4, bare=5, water=6, cloud=9, shadow=3.
    scl = np.array([4, 5, 6, 9, 3], dtype=np.uint8)
    assert observation_valid_mask(scl).tolist() == [True, True, True, False, False]
    assert vegetation_land_mask(scl).tolist() == [True, True, False, False, False]

