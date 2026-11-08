"""Phase 2.2 — research run provenance. Every experiment writes a manifest
with input hashes, config, software versions and scope markers."""
from __future__ import annotations

import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

SCOPE_MARKERS = {
    "kind": "RESEARCH_ONLY",
    "estimates": "MODEL_ESTIMATE / SCENARIO (hypothetical shift windows)",
    "forbidden_claims": [
        "health-risk probability",
        "heatstroke incidence",
        "mortality",
        "productivity loss",
        "measured WBGT",
        "policy intervention effects",
    ],
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_manifest(out_dir: Path, run: dict) -> Path:
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys_version(),
        "inputs": run.get("inputs", {}),
        "config": run.get("config", {}),
        "outputs": run.get("outputs", {}),
        "scope": SCOPE_MARKERS,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "run_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def sys_version() -> dict:
    return {"platform": platform.platform(), "python": platform.python_version()}
