from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.tools.event_selection import M4AEventSelectionPipeline  # noqa: E402


def main() -> None:
    result = M4AEventSelectionPipeline(PROJECT_DIR).run()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
