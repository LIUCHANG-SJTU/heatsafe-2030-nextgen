from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.tools.landsat import LandsatM2Pipeline, LandsatPaths  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the M2 Landsat pilot pipeline")
    parser.add_argument(
        "--stage",
        choices=("stac", "qa", "all"),
        default="all",
        help="Stop after the requested live stage; cache makes all stages resumable.",
    )
    args = parser.parse_args()
    pipeline = LandsatM2Pipeline(
        LandsatPaths(PROJECT_DIR),
        settings.landsat_stac_url,
        settings.landsat_collection,
        settings.landsat_search_start,
        settings.landsat_search_end,
        settings.landsat_max_scene_cloud_cover,
    )
    items, candidates = pipeline.search()
    print(f"STAC PASS: {len(candidates)} candidates")
    if args.stage == "stac":
        return
    screened = pipeline.screen_candidates(items, candidates)
    print("QA PASS:", [(item.scene_id, item.pilot_valid_fraction) for item in screened])
    if args.stage == "qa":
        return
    artifact = pipeline.run()
    print(f"M2 PASS: {len(artifact.grids)} grids, scene={artifact.scene_id}")


if __name__ == "__main__":
    main()

