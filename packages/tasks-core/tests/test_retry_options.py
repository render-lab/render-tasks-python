import asyncio
from email.utils import formatdate

import httpx
import pytest
from render_lab_tasks_core.http import ApiError, HttpClient, HttpRetryOptions
from render_lab_tasks_core.poll import await_retry


async def test_retry_after_then_jitter_cap_and_bounded_exhaustion():
    calls, delays = [], []
    responses = [(429, {"retry-after": "0"}), (503, {"retry-after": "bad"}), (503, {})]

    def handle(request):
        calls.append(request)
        status, headers = responses.pop(0)
        return httpx.Response(status, headers=headers, text="busy")

    async def sleep(ms):
        delays.append(ms)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = HttpClient(
            http,
            "https://test",
            retry=HttpRetryOptions(
                max_retries=2, base_delay_ms=100, max_delay_ms=150, sleep=sleep, random=lambda: 0.5
            ),
        )
        with pytest.raises(ApiError, match="503"):
            await client.call("/a", method="POST", body={"a": 1})
    assert delays == [0, 75]
    assert len(calls) == 3
    assert all(request.content == b'{"a":1}' for request in calls)


@pytest.mark.parametrize("kind", ["default", "permanent", "transport", "cancel"])
async def test_no_hidden_retry_or_cancelled_sleep(kind):
    calls = []

    def handle(request):
        calls.append(request)
        if kind == "transport":
            raise httpx.ConnectError("offline")
        return httpx.Response(400 if kind == "permanent" else 429)

    async def sleep(ms):
        raise asyncio.CancelledError

    retry = (
        None if kind == "default" else HttpRetryOptions(max_retries=2, base_delay_ms=1, sleep=sleep)
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        with pytest.raises((ApiError, httpx.ConnectError, asyncio.CancelledError)):
            await HttpClient(http, "https://test", retry=retry).call("/a")
    assert len(calls) == 1


def test_http_date_and_await_retry(monkeypatch):
    monkeypatch.setattr("render_lab_tasks_core.http.time.time", lambda: 1000)
    options = HttpRetryOptions(max_retries=1, base_delay_ms=50)
    assert (
        options.delay(
            0, httpx.Response(429, headers={"retry-after": formatdate(1002, usegmt=True)})
        )
        == 2000
    )
    assert (
        options.delay(0, httpx.Response(429, headers={"retry-after": formatdate(999, usegmt=True)}))
        == 0
    )
    assert await_retry(every_ms=3000, for_ms=10000) == {
        "max_retries": 4,
        "wait_duration_ms": 3000,
        "backoff_scaling": 1,
    }
    with pytest.raises(ValueError):
        await_retry(every_ms=0, for_ms=1)


async def test_retry_after_above_budget_propagates_without_sleep():
    calls = []

    async def sleep(ms):
        raise AssertionError("Long Retry-After must not sleep")

    def handle(request):
        calls.append(request)
        return httpx.Response(429, headers={"retry-after": "827"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        with pytest.raises(ApiError):
            await HttpClient(
                http,
                "https://test",
                retry=HttpRetryOptions(max_retries=2, base_delay_ms=100, sleep=sleep),
            ).call("/a")
    assert len(calls) == 1


async def test_http_error_survives_unreadable_response_body():
    from render_lab_tasks_core.http import throw_if_not_ok

    class BrokenBody(httpx.AsyncByteStream):
        async def __aiter__(self):
            raise httpx.ReadError("broken stream")
            yield b""  # pragma: no cover

    with pytest.raises(ApiError, match="API failed: 503") as error:
        await throw_if_not_ok(httpx.Response(503, stream=BrokenBody()), "API")
    assert error.value.status == 503
