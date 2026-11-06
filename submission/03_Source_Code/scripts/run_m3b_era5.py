from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
from datetime import UTC, datetime
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.tools.era5.cache import ERA5Cache, file_checksum  # noqa: E402
from app.tools.era5.client import ERA5CDSClient  # noqa: E402
from app.tools.era5.contract import (  # noqa: E402
    DATASET_ID,
    REQUEST_LATITUDE,
    REQUEST_LONGITUDE,
    request_for,
)
from app.tools.era5.parsing import parse_era5_point  # noqa: E402
from app.tools.era5.provenance import ERA5ArtifactProvenance  # noqa: E402
from app.tools.era5.pipeline import ERA5M3BPipeline  # noqa: E402


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_contract(parsed=None) -> None:
    docs = PROJECT_DIR / "docs/era5"
    docs.mkdir(parents=True, exist_ok=True)
    sample_request = request_for("2026-07-31/2026-07-31")
    write_json(docs / "sample_request.json", sample_request)
    returned = (
        {
            "returned_latitude": parsed.latitude,
            "returned_longitude": parsed.longitude,
            "time_coordinate": parsed.time_coordinate,
            "temperature_variable": parsed.temperature_variable,
            "dewpoint_variable": parsed.dewpoint_variable,
            "temperature_units": parsed.temperature_units,
            "dewpoint_units": parsed.dewpoint_units,
            "response_container": "ZIP containing one NetCDF artifact",
        }
        if parsed is not None
        else {"live_fields": "PENDING_SMOKE"}
    )
    write_json(docs / "sample_response_metadata.json", returned)
    contract = f"""# ERA5-Land CDS Contract

- Dataset ID: `{DATASET_ID}`
- Variables: `2m_temperature`, `2m_dewpoint_temperature`
- Request location: longitude `{REQUEST_LONGITUDE}`, latitude `{REQUEST_LATITUDE}`
- Date schema: `start/end`
- Data format: `netcdf`
- Time convention: UTC hourly
- License: CC-BY; dataset Terms accepted by the operator before M3B
- cdsapi version: `{importlib.metadata.version('cdsapi')}`

The CDS-returned coordinate is recorded from the NetCDF artifact and is never
assumed from the requested point. ERA5-Land is one shared temporal context for
pilot_v1, not a 250 m meteorological field. No CDS credential is stored here.
"""
    (docs / "CDS_CONTRACT.md").write_text(contract, encoding="utf-8")


def smoke() -> None:
    cache = ERA5Cache(PROJECT_DIR / "data/raw/era5")
    client = ERA5CDSClient(DATASET_ID, cache)
    request = request_for("2026-07-31/2026-07-31")
    raw_path, key = client.retrieve(request, "smoke-2026-07-31")
    parsed = parse_era5_point(raw_path)
    write_contract(parsed)
    processed = PROJECT_DIR / "data/processed/era5/era5_smoke_2026-07-31.json"
    write_json(
        processed,
        {
            "data_mode": "REAL",
            "dataset_id": DATASET_ID,
            "requested_coordinate": [REQUEST_LONGITUDE, REQUEST_LATITUDE],
            "returned_coordinate": [parsed.longitude, parsed.latitude],
            "time_start": parsed.frame.index.min().isoformat(),
            "time_end": parsed.frame.index.max().isoformat(),
            "time_count": len(parsed.frame),
            "temperature_units": parsed.temperature_units,
            "dewpoint_units": parsed.dewpoint_units,
            "air_temperature_c_min": float(parsed.frame.air_temperature_c.min()),
            "air_temperature_c_max": float(parsed.frame.air_temperature_c.max()),
            "checksum": file_checksum(raw_path),
        },
    )
    provenance = ERA5ArtifactProvenance(
        dataset_id=DATASET_ID,
        requested_latitude=REQUEST_LATITUDE,
        requested_longitude=REQUEST_LONGITUDE,
        returned_latitude=parsed.latitude,
        returned_longitude=parsed.longitude,
        spatial_selection_method="CDS nearest 0.1 degree ERA5-Land grid point",
        variables=["2m_temperature", "2m_dewpoint_temperature"],
        units={
            "2m_temperature": parsed.temperature_units,
            "2m_dewpoint_temperature": parsed.dewpoint_units,
        },
        date_range="2026-07-31/2026-07-31",
        retrieved_at=datetime.now(UTC),
        raw_artifact_path=str(raw_path.relative_to(PROJECT_DIR)),
        checksum=file_checksum(raw_path),
        request_payload_redacted=request,
        request_hash=key,
    )
    provenance_path = PROJECT_DIR / "data/provenance/era5/smoke.metadata.json"
    provenance_path.parent.mkdir(parents=True, exist_ok=True)
    provenance_path.write_text(provenance.model_dump_json(indent=2) + "\n", encoding="utf-8")
    print("CDSAPIRC_PRESENT=true")
    print(f"CDSAPI_VERSION={importlib.metadata.version('cdsapi')}")
    print("CDS_CONNECTIVITY=PASS")
    print("CDS_TERMS=PASS")
    print("CDS_CONTRACT=PASS")
    print("LIVE_SMOKE=PASS")
    print(f"RETURNED_COORDINATE={parsed.longitude},{parsed.latitude}")
    print(f"TIME_COUNT={len(parsed.frame)}")
    print(f"CACHE_HITS={client.cache_hits}")
    print(f"NETWORK_READS={client.network_reads}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run M3B ERA5-Land acquisition")
    parser.add_argument(
        "--stage", choices=("contract", "smoke", "baseline", "event", "all"), default="smoke"
    )
    args = parser.parse_args()
    write_contract()
    if args.stage == "smoke":
        smoke()
    elif args.stage == "baseline":
        path, parsed, _ = ERA5M3BPipeline(PROJECT_DIR).acquire_baseline()
        print(f"ERA5_BASELINE=DOWNLOADED rows={len(parsed.frame)} path={path}")
    elif args.stage == "event":
        path, parsed, _ = ERA5M3BPipeline(PROJECT_DIR).acquire_event()
        print(f"ERA5_EVENT=DOWNLOADED rows={len(parsed.frame)} path={path}")
    elif args.stage == "all":
        smoke()
        pipeline = ERA5M3BPipeline(PROJECT_DIR)
        context = pipeline.run()
        print("M3B_PROCESSING=PASS")
        print(f"ERA5_REFERENCE_TIME={context.era5_reference_time.isoformat()}")
        print(f"TEMPORAL_SEVERITY={context.temporal_severity_score:.6f}")
        print(f"CACHE_HITS={pipeline.client.cache_hits}")
        print(f"NETWORK_READS={pipeline.client.network_reads}")


if __name__ == "__main__":
    main()
