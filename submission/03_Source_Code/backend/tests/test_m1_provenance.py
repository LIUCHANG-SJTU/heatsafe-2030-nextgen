from datetime import UTC, datetime

from app.tools.worldpop.provenance import WorldPopApiProvenance, file_checksum


def test_worldpop_provenance_required_fields_and_checksum(tmp_path) -> None:
    raw = tmp_path / "response.json"
    raw.write_text('{"task_id":"abc","status":"success"}\n', encoding="utf-8")
    provenance = WorldPopApiProvenance(
        dataset="WorldPop Global 2 Population Data",
        api_url="https://api.worldpop.org/v2",
        endpoint="/agesex",
        year=2026,
        resolution="100m",
        data_source="WorldPop Global 2 Population Data",
        grid_id="HZP-0001",
        geometry_wgs84={"type": "Polygon", "coordinates": []},
        task_id="abc",
        request_hash="0" * 64,
        submitted_at=datetime.now(UTC),
        retrieved_at=datetime.now(UTC),
        raw_response_path=str(raw),
        checksum=file_checksum(raw),
    )
    assert provenance.data_mode == "REAL"
    assert provenance.license == "CC BY 4.0"
    assert provenance.checksum == file_checksum(raw)
    assert "no asserted mapping" in provenance.provenance_note.lower()

