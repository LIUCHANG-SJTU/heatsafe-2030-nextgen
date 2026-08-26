from __future__ import annotations

import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.fixtures.pipeline import write_fixture_dataset  # noqa: E402


def main() -> None:
    grid_path = PROJECT_DIR / "data/processed/fixture_grids.json"
    provenance_path = PROJECT_DIR / "data/provenance/fixture_grids.metadata.json"
    write_fixture_dataset(grid_path, provenance_path)
    print(f"DATA_MODE=FIXTURE grids={grid_path}")
    print(f"provenance={provenance_path}")


if __name__ == "__main__":
    main()

