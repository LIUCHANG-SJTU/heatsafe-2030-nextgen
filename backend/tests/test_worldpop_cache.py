from datetime import UTC, datetime

import httpx
import pytest

from app.tools.worldpop import (
    RequestBudget,
    WorldPopCache,
    WorldPopClient,
    WorldPopEndpoint,
    WorldPopQuery,
    request_hash,
)
from app.tools.worldpop.cache import RequestBudgetExceeded


GEOMETRY = {
    "type": "Polygon",
    "coordinates": [[[120.0, 30.0], [120.01, 30.0], [120.01, 30.01], [120.0, 30.0]]],
}


def query() -> WorldPopQuery:
    return WorldPopQuery(
        endpoint=WorldPopEndpoint.AGESEX,
        geojson=GEOMETRY,
        year=2026,
        resolution="100m",
        sex="both",
    )


def test_request_hash_stability() -> None:
    first = request_hash(query())
    second = request_hash(WorldPopQuery.model_validate(query().model_dump()))
    assert first == second


def test_cache_hit_makes_no_http_request(tmp_path) -> None:
    cache = WorldPopCache(tmp_path / "cache")
    key = request_hash(query())
    cache.write_json(
        cache.response_path(key),
        {
            "request_hash": key,
            "task_id": "cached-task",
            "submitted_at": datetime.now(UTC).isoformat(),
            "retrieved_at": datetime.now(UTC).isoformat(),
            "result": {"total_population": 10, "agesex_pyramid": []},
        },
    )

    def fail_if_called(request):
        raise AssertionError("HTTP must not be called on cache hit")

    client = WorldPopClient(
        "https://api.worldpop.org/v2",
        cache,
        RequestBudget(cache.manifests / "budget.json", 10),
        http_client=httpx.Client(transport=httpx.MockTransport(fail_if_called)),
    )
    result = client.execute(query())
    assert result.cache_hit is True
    assert client.cache_hits == 1
    assert client.http_request_count == 0


def test_resume_from_pending_task_without_resubmission(tmp_path) -> None:
    cache = WorldPopCache(tmp_path / "cache")
    key = request_hash(query())
    cache.write_json(
        cache.task_path(key),
        {
            "request_hash": key,
            "task_id": "resumed-task",
            "status": "pending",
            "submitted_at": datetime.now(UTC).isoformat(),
        },
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path.endswith("/tasks/resumed-task")
        return httpx.Response(
            200,
            json={
                "task_id": "resumed-task",
                "status": "success",
                "result": {"total_population": 12, "agesex_pyramid": []},
            },
        )

    client = WorldPopClient(
        "https://api.worldpop.org/v2",
        cache,
        RequestBudget(cache.manifests / "budget.json", 10),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=lambda _: None,
    )
    result = client.execute(query())
    assert result.task_id == "resumed-task"
    assert client.http_request_count == 1
    assert cache.response_path(key).exists()


def test_request_budget_stops_and_persists(tmp_path) -> None:
    path = tmp_path / "budget.json"
    budget = RequestBudget(path, 1)
    budget.consume()
    with pytest.raises(RequestBudgetExceeded, match="exhausted"):
        budget.consume()
    resumed = RequestBudget(path, 1)
    assert resumed.count == 1
    assert resumed.remaining == 0
