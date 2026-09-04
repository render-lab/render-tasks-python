from unittest.mock import AsyncMock

import httpx
import pytest
from render_lab_tasks_core.http import ApiError, HttpClient, is_retryable
from render_lab_tasks_core.poll import poll_gate, poll_until


async def test_lazy_async_auth_override_raw_body_and_text():
    calls = []
    auth = AsyncMock(return_value={"Authorization": "Bearer token"})

    async def handle(request):
        calls.append(request)
        return httpx.Response(200, text="value")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = HttpClient(http, lambda: "https://example.test", auth=auth)
        auth.assert_not_called()
        result = await client.call(
            "/value",
            method="PUT",
            body={"ignored": True},
            raw_body="raw",
            headers={"Content-Type": "text/plain", "authorization": "override"},
            response_type="text",
        )
    assert result == "value"
    assert len(calls) == 1
    assert calls[0].headers["authorization"] == "override"
    assert calls[0].headers["content-type"] == "text/plain"
    assert calls[0].content == b"raw"


@pytest.mark.parametrize("status", [400, 404, 429, 500, 503])
async def test_http_errors_never_retry_in_process(status):
    calls = 0

    async def handle(request):
        nonlocal calls
        calls += 1
        return httpx.Response(status, text="error")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        with pytest.raises(ApiError, match=f"HTTP /x failed: {status} error") as caught:
            await HttpClient(http, "https://example.test").call("/x")
    assert caught.value.status == status
    assert calls == 1
    assert is_retryable(status) == (status == 429 or status >= 500)


@pytest.mark.parametrize("text", ["", "not json"])
async def test_empty_and_malformed_json_follow_reference(text):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, text=text))
    ) as http:
        assert await HttpClient(http, "https://example.test").call("/x") is None


@pytest.mark.parametrize("value", [0, "", [], {}])
async def test_presence_poll_preserves_falsy_json_values(value):
    check = AsyncMock(return_value=value)
    assert await poll_until(check, "waiting") == value
    check.assert_awaited_once()


@pytest.mark.parametrize("value", [None, False])
async def test_presence_poll_waits_only_for_none_or_false(value):
    with pytest.raises(RuntimeError, match="waiting"):
        await poll_until(AsyncMock(return_value=value), "waiting")


@pytest.mark.parametrize("state", ["wait", "fail", "done"])
async def test_gate_performs_write_only_when_done(state):
    write = AsyncMock(return_value={"merged": True})
    if state == "done":
        assert await poll_gate(
            AsyncMock(return_value=state), write, wait_message="pending", fail_message="failed"
        ) == {"merged": True}
        write.assert_awaited_once()
    else:
        with pytest.raises(RuntimeError, match="pending" if state == "wait" else "failed"):
            await poll_gate(
                AsyncMock(return_value=state), write, wait_message="pending", fail_message="failed"
            )
        write.assert_not_called()
