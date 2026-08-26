from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.tools.method_audit import run_m3b1_audit  # noqa: E402


if __name__ == "__main__":
    print(json.dumps(run_m3b1_audit(PROJECT_DIR), indent=2))
