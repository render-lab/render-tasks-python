import importlib
import inspect
import json
from pathlib import Path

import httpx
import pytest
from render_lab_tasks_snowflake.client import Client, to_binding


async def test_no_key_until_call_and_no_hidden_retry():
    calls = []

    async def handle(request):
        calls.append(request)
        return httpx.Response(503, text="unavailable")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = Client(http, {})
        with pytest.raises(ValueError, match="SNOWFLAKE_ACCOUNT_URL is required"):
            await client.get_statement_status(
                {"statementHandle": "h", "requestId": "12345678-1234-1234-1234-123456789abc"}
            )
        assert not calls
        client = Client(
            http, {"SNOWFLAKE_ACCOUNT_URL": "https://fixture.invalid", "SNOWFLAKE_TOKEN": "fake"}
        )
        with pytest.raises(RuntimeError, match="503"):
            await client.execute(
                {"statement": "select 1", "requestId": "12345678-1234-1234-1234-123456789abc"}
            )
        assert len(calls) == 1


@pytest.mark.parametrize("value", [float("inf"), float("nan"), -float("inf")])
def test_nonfinite_bindings_rejected(value):
    with pytest.raises(ValueError, match="non-finite"):
        to_binding(value)


def test_all_three_pack_wrapper_signatures_and_source_retry_policies():
    root = Path(__file__).parents[3]
    for pack in ("kv", "postgres", "snowflake"):
        fixture = json.loads((root / f"scripts/fixtures/batch4-{pack}.json").read_text())
        module = importlib.import_module(
            f"render_lab_tasks_{'render_' if pack != 'snowflake' else ''}{pack}.tasks"
        )
        for case in fixture:
            task = module.app._registry.get_task(case["task"])
            assert list(inspect.signature(task.func).parameters) == ["ctx", "input"]
            policy = task.options.retry
            expected = case["expected"]["retry"]
            assert policy.max_retries == expected["maxRetries"]
            assert policy.wait_duration_ms == expected["waitDurationMs"]
            assert policy.backoff_scaling == expected["backoffScaling"]


@pytest.mark.parametrize("seconds,expected", [(None, 75), (120, 150)])
async def test_sync_read_timeout_allows_statement_window(seconds, expected):
    captured = []

    async def handle(request):
        captured.append(request.extensions["timeout"])
        return httpx.Response(202, json={"statementHandle": "h"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = Client(
            http, {"SNOWFLAKE_ACCOUNT_URL": "https://fixture.invalid", "SNOWFLAKE_TOKEN": "fake"}
        )
        data = {"statement": "SELECT 1", "requestId": "12345678-1234-1234-1234-123456789abc"}
        if seconds is not None:
            data["timeoutSeconds"] = seconds
        await client.execute(data)
    assert captured[0]["read"] == expected
    assert captured[0]["connect"] == 30
