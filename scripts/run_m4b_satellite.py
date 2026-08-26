from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.tools.demo_aoi.satellite_pipeline import M4BSatellitePipeline  # noqa: E402


if __name__ == "__main__":
    print(json.dumps(M4BSatellitePipeline(PROJECT_DIR).run(), indent=2))
