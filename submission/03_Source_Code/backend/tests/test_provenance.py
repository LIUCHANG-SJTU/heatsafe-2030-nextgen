import hashlib
import json

from app.fixtures.pipeline import write_fixture_dataset
from app.models.provenance import ProvenanceRecord


def test_fixture_sidecar_is_complete_and_matches_file(tmp_path) -> None:
    grid_path = tmp_path / "raw" / "fixture.json"
    provenance_path = tmp_path / "provenance" / "fixture.metadata.json"
    write_fixture_dataset(grid_path, provenance_path)

    record = ProvenanceRecord.model_validate_json(
        provenance_path.read_text(encoding="utf-8")
    )
    digest = hashlib.sha256(grid_path.read_bytes()).hexdigest()
    assert record.checksum == f"sha256:{digest}"
    assert record.data_mode == "FIXTURE"
    assert record.dataset
    assert record.provider
    assert record.source_url
    assert record.time_range
    assert record.license

    grid_payload = json.loads(grid_path.read_text(encoding="utf-8"))
    assert grid_payload["data_mode"] == "FIXTURE"
    assert "not a real analysis" in grid_payload["warning"].lower()
    assert len(grid_payload["cells"]) == 100

