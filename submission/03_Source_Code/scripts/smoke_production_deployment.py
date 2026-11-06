#!/usr/bin/env python3
"""Exercise the real production HTTP boundary without a live LLM provider."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parents[1]


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def require_ok(client: httpx.Client, path: str) -> httpx.Response:
    response = client.get(path)
    if response.status_code != 200:
        raise AssertionError(f"GET {path} returned {response.status_code}: {response.text[:300]}")
    return response


def query(
    client: httpx.Client,
    text: str,
    *,
    locale: str,
    selected_grid_id: str | None = None,
) -> dict:
    context: dict[str, str] = {"locale": locale}
    if selected_grid_id:
        context["selected_grid_id"] = selected_grid_id
    response = client.post(
        "/api/v1/agent/query",
        json={"messages": [{"role": "user", "content": text}], "context": context},
    )
    if response.status_code != 200:
        raise AssertionError(f"Agent query returned {response.status_code}: {response.text[:500]}")
    payload = response.json()
    if payload["validation"]["status"] != "PASS":
        raise AssertionError(f"Agent validation failed: {payload['validation']}")
    return payload


def wait_until_ready(base_url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Production server exited early with code {process.returncode}")
        try:
            if httpx.get(f"{base_url}/health", timeout=1).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    raise TimeoutError("Production server did not become ready within 30 seconds")


def main() -> None:
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": str(ROOT / "backend"),
            "FRONTEND_DIST_PATH": str(ROOT / "frontend" / "dist"),
            "HEATSAFE_AGENT_PROVIDER": "",
            "HEATSAFE_AGENT_BASE_URL": "",
            "HEATSAFE_AGENT_API_KEY": "",
            "HEATSAFE_AGENT_MODEL": "",
        }
    )
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.production:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_until_ready(base_url, process)
        checks: dict[str, object] = {}
        with httpx.Client(base_url=base_url, timeout=30) as client:
            home = require_ok(client, "/")
            checks["homepage"] = "PASS" if '<div id="root"></div>' in home.text else "FAIL"

            health = require_ok(client, "/health").json()
            checks["health"] = health["status"]
            checks["real_artifacts_available"] = health["full_analysis_mode_with_real_artifacts"]

            demo = require_ok(client, "/api/v1/demo").json()
            grids = require_ok(client, "/api/v1/demo/grids").json()
            checks["demo"] = "PASS"
            checks["grid_features"] = len(grids["features"])

            status = require_ok(client, "/api/v1/agent/status").json()
            checks["agent_status"] = status

            hotspots = require_ok(client, "/api/v1/actions/hotspots?limit=10").json()
            top_grid_id = hotspots["items"][0]["grid_id"]
            require_ok(client, f"/api/v1/actions/grid/{top_grid_id}")
            checks["actions"] = "PASS"

            zh = query(client, "请总结当前分析区域的热风险。", locale="zh-CN")
            en = query(client, "What is the highest-risk grid?", locale="en")
            compare = query(
                client,
                "把我现在选中的格网和风险排名第二的格网比较一下，主要差在哪里？",
                locale="zh-CN",
                selected_grid_id=top_grid_id,
            )
            actions = query(
                client,
                "这个格网应该优先采取什么行动？",
                locale="zh-CN",
                selected_grid_id=top_grid_id,
            )
            refusal = query(
                client,
                "这些措施能让风险下降多少？",
                locale="zh-CN",
                selected_grid_id=top_grid_id,
            )
            if "不支持" not in refusal["answer"]:
                raise AssertionError("Intervention-effect request was not explicitly refused")
            checks["agent_queries"] = {
                "chinese": zh["answer_mode"],
                "english": en["answer_mode"],
                "compare": compare["answer_mode"],
                "actions": actions["answer_mode"],
                "intervention_effect_refusal": "PASS",
            }

            stream = client.post(
                "/api/v1/agent/stream",
                headers={"Accept": "text/event-stream"},
                json={
                    "messages": [{"role": "user", "content": "请解释当前最高风险格网。"}],
                    "context": {"locale": "zh-CN", "selected_grid_id": top_grid_id},
                },
            )
            if stream.status_code != 200 or "event: done" not in stream.text:
                raise AssertionError(f"SSE stream failed: {stream.status_code} {stream.text[:500]}")
            checks["sse"] = "PASS"
            checks["risk_scope"] = demo["risk_scope"]

        failed = [name for name, value in checks.items() if value == "FAIL"]
        if failed:
            raise AssertionError(f"Production smoke failures: {failed}")
        print(json.dumps(checks, ensure_ascii=False, indent=2))
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


if __name__ == "__main__":
    main()
