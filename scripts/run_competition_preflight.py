#!/usr/bin/env python3
"""Read-only competition preflight for the HeatSafe dashboard and Agent."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
SCIENCE_JSON = ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.json"
SCIENCE_GEOJSON = ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.geojson"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get_json(url: str) -> dict:
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=5) as response:  # noqa: S310 - fixed local preflight URL
        return json.loads(response.read().decode("utf-8"))


def git_sha() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def main() -> int:
    checks: dict[str, object] = {"git_sha": git_sha()}
    failures: list[str] = []
    for name, path in (("science_json_sha256", SCIENCE_JSON), ("science_geojson_sha256", SCIENCE_GEOJSON)):
        if path.exists():
            checks[name] = sha256(path)
        else:
            checks[name] = None
            failures.append(name)

    base_url = os.getenv("HEATSAFE_PREFLIGHT_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        health = get_json(f"{base_url}/health")
        demo = get_json(f"{base_url}/api/v1/demo")
        grids = get_json(f"{base_url}/api/v1/demo/grids")
        status = get_json(f"{base_url}/api/v1/agent/status")
        checks.update({
            "health_status": health.get("status"),
            "demo_id": demo.get("demo_id"),
            "demo_revision": demo.get("demo_revision"),
            "data_mode": demo.get("data_mode"),
            "risk_scope": demo.get("risk_scope"),
            "agent_enabled": status.get("enabled"),
            "provider_kind": status.get("provider_kind"),
            "model": status.get("model"),
            "tool_count": len(status.get("tools", [])),
        })
        checks["grid_count"] = len(grids.get("features", []))
        demo_summary = demo.get("summary", {})
        checks["analyzable_land_count"] = demo_summary.get("analyzable_land_grid_count")
        checks["water_count"] = demo_summary.get("water_excluded_grid_count")
        if checks["grid_count"] != 400:
            failures.append("grid_count")
        if checks["analyzable_land_count"] != 315:
            failures.append("analyzable_land_count")
        if checks["water_count"] != 85:
            failures.append("water_count")
        if len(status.get("tools", [])) != 7:
            failures.append("tools")
        if status.get("scenario_simulation") is not False:
            failures.append("scenario_simulation")
        if status.get("external_web") is not False:
            failures.append("external_web")
        checks["provider_configured"] = bool(
            os.getenv("HEATSAFE_AGENT_PROVIDER")
            and os.getenv("HEATSAFE_AGENT_BASE_URL")
            and os.getenv("HEATSAFE_AGENT_API_KEY")
            and os.getenv("HEATSAFE_AGENT_MODEL")
        )
        if not checks["provider_configured"]:
            failures.append("provider_configured")
    except (OSError, URLError, ValueError, json.JSONDecodeError) as error:
        checks["api_error"] = type(error).__name__
        failures.append("api")

    checks["frontend_build"] = (ROOT / "frontend/dist/index.html").exists()
    if not checks["frontend_build"]:
        failures.append("frontend_build")
    checks["ready"] = not failures
    checks["failures"] = failures
    checks.update({
        "GIT_SHA": checks["git_sha"],
        "SCIENCE_HASH": checks.get("science_json_sha256"),
        "API_V1": "PASS" if "api" not in failures else "FAIL",
        "GRID_COUNT": checks.get("grid_count"),
        "AGENT_ENABLED": checks.get("agent_enabled", False),
        "PROVIDER": checks.get("provider_kind", "not_configured"),
        "MODEL": checks.get("model", ""),
        "TOOLS": checks.get("tool_count", 0),
        "SCENARIO_SIMULATION": False,
        "EXTERNAL_WEB": False,
        "FRONTEND_BUILD": "PASS" if checks["frontend_build"] else "FAIL",
        "READY": not failures,
    })
    print(json.dumps({"COMPETITION_PREFLIGHT": "PASS" if not failures else "FAIL", **checks}, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
