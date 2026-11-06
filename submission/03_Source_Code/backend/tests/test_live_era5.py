from pathlib import Path

import pytest

from app.config import PROJECT_DIR
from app.tools.era5.cache import ERA5Cache
from app.tools.era5.client import ERA5CDSClient
from app.tools.era5.contract import DATASET_ID, request_for
from app.tools.era5.parsing import parse_era5_point


@pytest.mark.live_era5
def test_live_era5_smoke_contract_uses_cached_real_response() -> None:
    client = ERA5CDSClient(DATASET_ID, ERA5Cache(PROJECT_DIR / "data/raw/era5"))
    path, _ = client.retrieve(request_for("2026-07-31/2026-07-31"), "smoke-2026-07-31")
    parsed = parse_era5_point(path)
    assert len(parsed.frame) == 24
    assert parsed.temperature_units == "K"
    assert parsed.dewpoint_units == "K"
    assert client.cache_hits == 1
    assert client.network_reads == 0
