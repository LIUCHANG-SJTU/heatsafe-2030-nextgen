from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.tools.demo_aoi.population_pipeline import (  # noqa: E402
    M4BPopulationPartial,
    M4BPopulationPipeline,
    WORLDPOP_REQUEST_BUDGET,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run M4B WorldPop screening and AOI selection")
    parser.add_argument("--request-budget", type=int, default=WORLDPOP_REQUEST_BUDGET)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    pipeline = M4BPopulationPipeline(PROJECT_DIR, request_budget=args.request_budget)
    try:
        result = pipeline.run()
    except M4BPopulationPartial as error:
        result = pipeline.write_partial_audit(str(error))
        print(json.dumps(result, indent=2))
        raise SystemExit(2)
    print(json.dumps(result, indent=2))
