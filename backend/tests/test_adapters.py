from datetime import date
from pathlib import Path

import pytest

from app.tools import (
    AcquisitionRequest,
    DataAdapterError,
    ERA5LandAdapter,
    LandsatSurfaceTemperatureAdapter,
    Sentinel2NDVIAdapter,
    WorldPopAgeSexAdapter,
    WorldPopPopulationAdapter,
)


@pytest.mark.parametrize(
    "adapter",
    [
        ERA5LandAdapter(),
        LandsatSurfaceTemperatureAdapter(),
        Sentinel2NDVIAdapter(),
        WorldPopPopulationAdapter(),
        WorldPopAgeSexAdapter(),
    ],
)
def test_m0_adapters_fail_explicitly_without_downloading(adapter) -> None:
    request = AcquisitionRequest(
        bbox=(120.08, 30.20, 120.11, 30.23),
        start_date=date(2026, 7, 1),
        end_date=date(2026, 7, 31),
        raw_cache=Path("data/raw"),
    )
    assert adapter.metadata.source_url
    assert adapter.metadata.dataset_id
    assert adapter.metadata.license_notes
    with pytest.raises(DataAdapterError, match="intentionally disabled in M0"):
        adapter.acquire(request)

