#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AGENT_ROOT = ROOT / "backend/app/agent"
OUTPUT = ROOT / "reports/m5b6_production_freeze_manifest.json"
SOURCE_SUFFIXES = {".py", ".txt"}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def source_files() -> list[Path]:
    return sorted(
        path
        for path in AGENT_ROOT.rglob("*")
        if path.is_file() and path.suffix in SOURCE_SUFFIXES and "__pycache__" not in path.parts
    )


def build_manifest() -> dict:
    files = []
    combined_lines = []
    for path in source_files():
        relative = path.relative_to(ROOT).as_posix()
        digest = sha256_bytes(path.read_bytes())
        files.append({"path": relative, "sha256": digest})
        combined_lines.append(f"{digest}  {relative}\n")
    return {
        "M5B6_PRODUCTION_FREEZE": "FROZEN",
        "ROOT": "backend/app/agent/",
        "INCLUDED_SUFFIXES": sorted(SOURCE_SUFFIXES),
        "FILE_COUNT": len(files),
        "FILES": files,
        "M5B6_PRODUCTION_IMPLEMENTATION_SHA256": sha256_bytes("".join(combined_lines).encode("utf-8")),
    }


if __name__ == "__main__":
    if OUTPUT.exists():
        raise SystemExit("production freeze manifest already exists")
    manifest = build_manifest()
    OUTPUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"M5B6_PRODUCTION_IMPLEMENTATION_SHA256={manifest['M5B6_PRODUCTION_IMPLEMENTATION_SHA256']}")
    print(f"M5B6_PRODUCTION_FILE_COUNT={manifest['FILE_COUNT']}")
