import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from redis.exceptions import ConnectionError
from render_lab_tasks_render_kv import tasks
from render_lab_tasks_render_kv.client import Client, Deps, dependencies
from render_lab_tasks_render_kv.retry import KV_RETRY

CASES = json.loads((Path(__file__).parents[3] / "scripts/fixtures/batch4-kv.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
async def test_pinned_ts_contract(case, ctx):
    commands = AsyncMock()
    commands.execute_command.side_effect = [s["result"] for s in case["sdk"]]
    raw = getattr(tasks, case["pythonExport"] + "_impl")
    expected = case["expected"]
    if "error" in expected:
        with pytest.raises(ValueError, match=expected["error"]):
            await raw(ctx, case["input"], deps=Deps(Client(commands)))
    else:
        assert await raw(ctx, case["input"], deps=Deps(Client(commands))) == expected["output"]
    assert [list(c.args) for c in commands.execute_command.call_args_list] == case["pythonCommands"]
    assert KV_RETRY.max_retries == expected["retry"]["maxRetries"]
    assert KV_RETRY.wait_duration_ms == expected["retry"]["waitDurationMs"]
    assert KV_RETRY.backoff_scaling == expected["retry"]["backoffScaling"]


async def test_failed_append_does_not_retry(ctx):
    commands = AsyncMock()
    commands.execute_command.side_effect = [3, ConnectionError("lost after append")]
    with pytest.raises(ConnectionError):
        await tasks.list_push_impl(
            ctx, {"key": "x", "values": ["a"], "ttlSeconds": 3}, deps=Deps(Client(commands))
        )
    assert commands.execute_command.call_count == 2


async def test_default_connection_is_lazy_and_no_retries(monkeypatch):
    with pytest.raises(ValueError, match="REDIS_URL is required"):
        async with dependencies(None):
            pass
    from render_lab_tasks_render_kv import client

    created = []

    def factory(url, **kwargs):
        created.append((url, kwargs))
        return AsyncMock()

    monkeypatch.setenv("REDIS_URL", "redis://fixture.invalid")
    monkeypatch.setattr(client.Redis, "from_url", factory)
    async with dependencies(None):
        pass
    assert created[0][1]["retry"].get_retries() == 0
    assert created[0][1]["retry_on_error"] == []
