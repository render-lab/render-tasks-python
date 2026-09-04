import asyncio
import json

import httpx
import pytest
from render_lab_tasks_core.bounded import (
    assert_byte_limit,
    bounded_binary,
    bounded_text,
    validate_byte_limit,
)
from render_lab_tasks_core.google_auth import GoogleAccessToken

ENV = {
    "GOOGLE_CLIENT_ID": "id",
    "GOOGLE_CLIENT_SECRET": "secret",
    "GOOGLE_REFRESH_TOKEN": "refresh",
}


async def test_refresh_is_lazy_single_flight_and_cached_until_margin():
    now = [100.0]
    calls = []

    async def handle(request):
        calls.append(request)
        await asyncio.sleep(0)
        return httpx.Response(200, json={"access_token": f"token-{len(calls)}", "expires_in": 3600})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        token = GoogleAccessToken(http, ENV, now=lambda: now[0])
        assert not calls
        assert await asyncio.gather(token(), token()) == ["token-1", "token-1"]
        assert len(calls) == 1
        assert calls[0].url == "https://oauth2.googleapis.com/token"
        assert (
            calls[0].content
            == b"client_id=id&client_secret=secret&refresh_token=refresh&grant_type=refresh_token"
        )
        now[0] = 3639
        assert await token() == "token-1"
        now[0] = 3640
        assert await token() == "token-2"


async def test_direct_token_rotation_wins_and_missing_credentials_fail_lazily():
    env = {}
    async with httpx.AsyncClient() as http:
        token = GoogleAccessToken(http, env)
        with pytest.raises(ValueError, match="GOOGLE_ACCESS_TOKEN"):
            await token()
        env["GOOGLE_ACCESS_TOKEN"] = "one"
        assert await token() == "one"
        env["GOOGLE_ACCESS_TOKEN"] = "two"
        assert await token() == "two"


async def test_failed_exchange_not_cached_and_error_does_not_echo_secrets():
    calls = []

    async def handle(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(503, text="secret refresh")
        return httpx.Response(200, json={"access_token": "ok"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        token = GoogleAccessToken(http, ENV)
        with pytest.raises(RuntimeError, match=r"failed \(503\)") as error:
            await token()
        assert "secret" not in str(error.value)
        assert len(calls) == 1
        assert await token() == "ok"


@pytest.mark.parametrize("value,limit,want", [("é🐍!", 5, "é"), ("é🐍!", 6, "é🐍"), ("", 1, "")])
def test_utf8_bounded_text(value, limit, want):
    result = bounded_text(value, limit)
    assert result["text"] == want
    assert result["byteCount"] == len(value.encode())
    assert result["returnedBytes"] == len(want.encode())
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("limit", [0, -1, True, 1.5, float("nan"), float("inf"), 1048577])
def test_invalid_budgets(limit):
    with pytest.raises(ValueError):
        validate_byte_limit(limit, 1048576)


def test_binary_all_or_nothing():
    assert bounded_binary(b"\x00\xff", "image/png", 2)["base64"] == "AP8="
    with pytest.raises(ValueError, match="above the maxBytes"):
        bounded_binary(b"123", "text/plain", 2)
    with pytest.raises(ValueError, match="reference"):
        assert_byte_limit("file", b"123", 2)


async def test_cancelled_waiter_does_not_cancel_shared_refresh():
    entered, release = asyncio.Event(), asyncio.Event()

    async def handle(request):
        entered.set()
        await release.wait()
        return httpx.Response(200, json={"access_token": "ok"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        token = GoogleAccessToken(http, ENV)
        first = asyncio.create_task(token())
        second = asyncio.create_task(token())
        await entered.wait()
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        release.set()
        assert await second == "ok"


async def test_last_cancelled_waiter_closes_refresh_before_returning():
    entered, cancelled = asyncio.Event(), asyncio.Event()

    async def handle(request):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        token = GoogleAccessToken(http, ENV)
        waiter = asyncio.create_task(token())
        await entered.wait()
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        assert cancelled.is_set()
        assert token._in_flight is None


async def test_new_caller_during_cancel_cleanup_starts_fresh_refresh():
    entered, cleaning, finish = asyncio.Event(), asyncio.Event(), asyncio.Event()
    calls = 0

    async def handle(request):
        nonlocal calls
        calls += 1
        if calls == 1:
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaning.set()
                await finish.wait()
        return httpx.Response(200, json={"access_token": "replacement"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        token = GoogleAccessToken(http, ENV)
        retiring = asyncio.create_task(token())
        await entered.wait()
        retiring.cancel()
        await cleaning.wait()
        assert await token() == "replacement"
        finish.set()
        with pytest.raises(asyncio.CancelledError):
            await retiring
        assert calls == 2


@pytest.mark.parametrize("payload", ["NaN", "Infinity", "-Infinity", '{"x": [NaN]}', "1e400"])
def test_json_decoder_rejects_nonfinite_numbers(payload):
    from render_lab_tasks_core.http import loads_json

    with pytest.raises(ValueError):
        loads_json(payload)
