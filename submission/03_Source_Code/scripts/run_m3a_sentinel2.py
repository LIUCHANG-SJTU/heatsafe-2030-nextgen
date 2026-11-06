from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.tools.sentinel2.pipeline import SentinelM3APipeline, SentinelPaths  # noqa: E402


def build_pipeline() -> SentinelM3APipeline:
    return SentinelM3APipeline(
        SentinelPaths(PROJECT_DIR),
        settings.sentinel_stac_url,
        settings.sentinel_collection,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run M3A Sentinel-2 pilot pipeline")
    parser.add_argument("--stage", choices=("stac", "scl", "all"), default="all")
    args = parser.parse_args()
    pipeline = build_pipeline()
    items, scaling = pipeline.contract_probe()
    print(
        f"STAC PASS: {len(items)} candidates; scale={scaling.scale:g}; "
        f"B04 offset={scaling.b04_offset:g}; B08 offset={scaling.b08_offset:g}"
    )
    if args.stage == "stac":
        return
    decision, _ = pipeline.select_scene(items)
    print(
        f"SCL PASS: window={decision.window}; scene={decision.selected_scene.scene_id}; "
        f"valid={decision.selected_scene.pilot_observation_valid_fraction:.6f}"
    )
    if args.stage == "scl":
        return
    artifact = pipeline.run()
    print(f"M3A PASS: {len(artifact.grids)} grids, scene={artifact.scene_ids[0]}")


if __name__ == "__main__":
    main()

