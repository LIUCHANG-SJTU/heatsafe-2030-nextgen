import httpx

from app.tools.worldpop import (
    WORLDPOP_AGESEX_DOI,
    WORLDPOP_AGESEX_URLS,
    WORLDPOP_POPULATION_DOI,
    WORLDPOP_POPULATION_URL,
    WorldPopRasterBackend,
    assess_range_response,
)


def test_m4c_worldpop_raster_metadata_contract() -> None:
    assert WORLDPOP_POPULATION_DOI == "10.5258/SOTON/WP00839"
    assert WORLDPOP_AGESEX_DOI == "10.5258/SOTON/WP00841"
    assert "R2025A/2026/CHN/v1/100m/constrained" in WORLDPOP_POPULATION_URL
    assert set(WORLDPOP_AGESEX_URLS) == {
        "00",
        "01",
        "05",
        "10",
        "65",
        "70",
        "75",
        "80",
        "85",
        "90",
    }
    assert all("chn_t_" in url for url in WORLDPOP_AGESEX_URLS.values())


def test_m4c_worldpop_window_not_full_download() -> None:
    body_read = False

    class FullRasterStream(httpx.SyncByteStream):
        def __iter__(self):
            nonlocal body_read
            body_read = True
            raise AssertionError("full raster response body must not be consumed")

    def handler(request: httpx.Request) -> httpx.Response:
        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": "920795037",
            "ETag": '"upstream-etag"',
            "Last-Modified": "Fri, 18 Jul 2025 16:16:43 GMT",
        }
        if request.method == "HEAD":
            return httpx.Response(200, headers=headers)
        assert request.headers["range"] == "bytes=0-65535"
        return httpx.Response(200, headers=headers, stream=FullRasterStream())

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        result = WorldPopRasterBackend(client=client).probe_remote_window(
            WORLDPOP_POPULATION_URL
        )
    finally:
        client.close()

    assert result.status == "FAIL"
    assert result.reason == "RANGE_REQUEST_NOT_HONORED"
    assert result.bytes_read == 0
    assert body_read is False


def test_m4c_worldpop_window_requires_exact_bounded_206() -> None:
    accepted, reason = assess_range_response(
        status_code=206,
        headers={
            "content-range": "bytes 0-65535/920795037",
            "content-length": "65536",
        },
        requested_bytes=65_536,
    )
    assert accepted is True
    assert reason == "RANGE_WINDOW_SUPPORTED"

    accepted, reason = assess_range_response(
        status_code=206,
        headers={
            "content-range": "bytes 0-65535/920795037",
            "content-length": "920795037",
        },
        requested_bytes=65_536,
    )
    assert accepted is False
    assert reason == "UNBOUNDED_RANGE_RESPONSE"
