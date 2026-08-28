from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.tools.worldpop.manual_ingest import (  # noqa: E402
    WORLDPOP_MANUAL_DIRECTORY,
    validate_manual_worldpop_files,
)


def main() -> int:
    selected_path = (
        PROJECT_DIR
        / "data/processed/demo_aoi_selection/m4b_selected_demo_aoi.json"
    )
    selected = json.loads(selected_path.read_text(encoding="utf-8"))
    bbox = tuple(selected["geometry"]["bbox_wgs84"])
    manual_directory = PROJECT_DIR / WORLDPOP_MANUAL_DIRECTORY
    result = validate_manual_worldpop_files(manual_directory, bbox)

    report_path = PROJECT_DIR / "reports/m4c_worldpop_manual_ingest_audit.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    status_path = PROJECT_DIR / "reports/m4c_status.json"
    status = {
        "m4c_status": result["m4c_status"],
        "manual_download_strategy": result["manual_download_strategy"],
        "manual_worldpop_ingest": result["manual_worldpop_ingest"],
        "required_file_count": result["required_file_count"],
        "present_file_count": result["present_file_count"],
        "valid_file_count": result["valid_file_count"],
        "missing_files": result["missing_files"],
        "invalid_files": result["invalid_files"],
        "manual_directory": str(manual_directory),
        "worldpop_backend": result["worldpop_backend"],
        "network_large_downloads": 0,
        "ready_for_local_raster_processing": result[
            "ready_for_local_raster_processing"
        ],
        "next_stage_started": False,
        "ready_for_stitch": "NO",
    }
    status_path.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
