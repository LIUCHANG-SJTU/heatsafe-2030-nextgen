#!/usr/bin/env python3
"""Build the clean, explicitly non-final HeatSafe competition rehearsal ZIP."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SUBMISSION = ROOT / "submission"
REPORTS = ROOT / "reports"
ZIP_PATH = REPORTS / "PLACEHOLDER_ID-热韧智行-HeatSafe2030.zip"
MARKER = SUBMISSION / ".heatsafe-submission-rehearsal"

PPT = REPORTS / "HeatSafe2030_UN_Data_Marathon_CN_CHAMPIONSHIP_FINAL.pptx"
PUBLIC_DATA = ROOT / "docs" / "PUBLIC_DATA_SOURCES.md"

SOURCE_DIRS = (
    "backend/app",
    "backend/tests",
    "frontend/src",
    "frontend/fixtures",
    "data/processed",
    "data/provenance",
    "docs",
    "scripts",
    "deployment",
)
SOURCE_FILES = (
    "Dockerfile",
    ".dockerignore",
    "README.md",
    "ENVIRONMENT.md",
    "DEPLOYMENT.md",
    "pytest.ini",
    "backend/pyproject.toml",
    "backend/Dockerfile",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/index.html",
    "frontend/tsconfig.json",
    "frontend/vite.config.ts",
    "frontend/vitest.config.ts",
)

SKIP_PARTS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "__pycache__",
    ".pytest_cache",
}
SKIP_SUFFIXES = {".pyc", ".pyo", ".zip", ".tar", ".gz", ".tif", ".tiff", ".nc"}
SECRET_ASSIGNMENT = re.compile(
    r"(?im)^[ \t]*[A-Z0-9_]*(?:API_KEY|TOKEN|PASSWORD|SECRET)[ \t]*=[ \t]*([^ \t\r\n#]+)"
)
SECRET_TOKENS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bAIza[A-Za-z0-9_-]{30,}\b"),
)


def safe_remove_submission() -> None:
    if not SUBMISSION.exists():
        return
    if not MARKER.exists():
        raise RuntimeError(f"Refusing to replace unmarked directory: {SUBMISSION}")
    shutil.rmtree(SUBMISSION)


def ignored(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    if any(part in SKIP_PARTS for part in relative.parts):
        return True
    if path.name == ".env" or (path.name.startswith(".env.") and path.name != ".env.example"):
        return True
    return path.suffix.lower() in SKIP_SUFFIXES


def copy_directory(relative: str, destination_root: Path) -> None:
    source = ROOT / relative
    destination = destination_root / relative
    for path in source.rglob("*"):
        if path.is_dir() or ignored(path):
            continue
        target = destination / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def scan_secrets(root: Path) -> list[str]:
    findings: list[str] = []
    for path in root.rglob("*"):
        if path.is_dir():
            continue
        if ".git" in path.parts or path.name == ".env":
            findings.append(f"prohibited path: {path.relative_to(root)}")
            continue
        if path.suffix.lower() in {".pptx", ".png", ".jpg", ".jpeg", ".parquet"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if path.name.startswith(".env"):
            for match in SECRET_ASSIGNMENT.finditer(text):
                value = match.group(1).strip().strip("\"'")
                if value and not value.startswith("<") and value.lower() not in {
                    "changeme",
                    "test",
                    "test-key",
                    "placeholder",
                }:
                    findings.append(f"non-empty secret assignment: {path.relative_to(root)}")
        if any(pattern.search(text) for pattern in SECRET_TOKENS):
            findings.append(f"credential-shaped token: {path.relative_to(root)}")
    return sorted(set(findings))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict[str, object]:
    if not PPT.is_file():
        raise FileNotFoundError(PPT)
    safe_remove_submission()
    SUBMISSION.mkdir(parents=True)
    MARKER.write_text("generated; safe to replace\n", encoding="ascii")

    shutil.copy2(PPT, SUBMISSION / "01_HeatSafe2030_Presentation.pptx")
    write_text(
        SUBMISSION / "02_HeatSafe2030_Presentation_Video_PLACEHOLDER.txt",
        "NOT FINAL\nReplace this file with the approved 8:30-9:30 MP4 presentation video.\n",
    )

    source_root = SUBMISSION / "03_Source_Code"
    for relative in SOURCE_DIRS:
        copy_directory(relative, source_root)
    for relative in SOURCE_FILES:
        source = ROOT / relative
        target = source_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

    environment = SUBMISSION / "04_Environment"
    environment.mkdir(parents=True)
    for relative in ("ENVIRONMENT.md", "DEPLOYMENT.md", "backend/pyproject.toml", "frontend/package.json", "frontend/package-lock.json"):
        source = ROOT / relative
        shutil.copy2(source, environment / source.name)
    shutil.copy2(ROOT / "deployment/.env.example", environment / ".env.example")

    write_text(
        SUBMISSION / "05_Access_Link.txt",
        "HeatSafe 2030\n\n"
        "Public Access: NOT DEPLOYED - replace before final submission\n"
        "Default language: 中文\nRecommended browser: Chrome / Edge\n"
        "Agent: deterministic fallback ready; live provider requires server-side configuration\n"
        "Scenario simulation: disabled\nExternal web access: disabled\n"
        "Data: public datasets only\n",
    )
    shutil.copy2(PUBLIC_DATA, SUBMISSION / "06_Public_Data_Sources.md")
    write_text(
        SUBMISSION / "07_Commitment_Form_PLACEHOLDER.txt",
        "NOT FINAL\nReplace this file with the complete handwritten-signature scan from handbook Appendix 2.\n",
    )
    write_text(
        SUBMISSION / "README_SUBMISSION.md",
        "# HeatSafe 2030 Submission Rehearsal\n\n"
        "This package is not the final competition submission. It verifies the required structure while four external items remain: the numeric team ID, public URL, approved video, and signed commitment form.\n\n"
        "The final ZIP must be named `数字标识码-热韧智行-HeatSafe2030.zip`. The public service requires no database. See `04_Environment/DEPLOYMENT.md` for deployment and verification.\n",
    )

    findings = scan_secrets(SUBMISSION)
    if findings:
        raise RuntimeError("Secret audit failed:\n" + "\n".join(findings))

    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(SUBMISSION.rglob("*")):
            if path.is_file() and path != MARKER:
                archive.write(path, path.relative_to(SUBMISSION))

    result = {
        "status": "REHEARSAL_ONLY",
        "submission_directory": str(SUBMISSION.relative_to(ROOT)),
        "zip": str(ZIP_PATH.relative_to(ROOT)),
        "zip_sha256": sha256(ZIP_PATH),
        "zip_bytes": ZIP_PATH.stat().st_size,
        "files": sum(1 for path in SUBMISSION.rglob("*") if path.is_file() and path != MARKER),
        "secret_audit": "PASS",
        "excluded": [".git", ".env", "node_modules", ".venv", "dist", "caches", "raw rasters", "reports"],
        "missing_final_items": ["numeric team ID", "public URL", "presentation video", "signed commitment form"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    build()
