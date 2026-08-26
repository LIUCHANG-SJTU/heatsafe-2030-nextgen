from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.tools.demo_aoi import write_m4b_geometry_artifacts  # noqa: E402


if __name__ == "__main__":
    geometry = write_m4b_geometry_artifacts(PROJECT_DIR)
    print(
        json.dumps(
            {
                "M4B_STAGE": "STAGE_1_GEOMETRY",
                "STATUS": "PASS",
                "SEARCH_CRS": geometry.projected_crs,
                "SEARCH_BBOX_WGS84": geometry.bbox_wgs84,
                "BASE_CANDIDATES": geometry.base_candidate_count,
                "NETWORK_ACCESSED": False,
            },
            indent=2,
        )
    )
