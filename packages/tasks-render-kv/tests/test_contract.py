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


@pytest.mark.parametrize(
    "method,input,result,expected",
    [
        ("incr", {"key": "k", "by": 1.0}, 1, [b"INCRBY", b"k", b"1"]),
        (
            "set",
            {"key": "k", "value": "v", "ttlSeconds": 30.0},
            True,
            [b"SET", b"k", b"v", b"EX", b"30"],
        ),
        ("expire", {"key": "k", "ttlSeconds": 30.0}, 1, [b"EXPIRE", b"k", b"30"]),
        (
            "lock",
            {"key": "k", "token": "t", "ttlSeconds": 30.0},
            True,
            [b"SET", b"k", b"t", b"EX", b"30", b"NX"],
        ),
        (
            "list_range",
            {"key": "k", "start": 0.0, "stop": -1.0},
            [],
            [b"LRANGE", b"k", b"0", b"-1"],
        ),
    ],
)
async def test_actual_redis_encoding(method, input, result, expected):
    from redis._parsers.encoders import Encoder

    encoder = Encoder("utf-8", "strict", False)
    commands = AsyncMock()
    commands.execute_command.return_value = result
    await getattr(Client(commands), method)(input)
    assert [encoder.encode(v) for v in commands.execute_command.call_args.args] == expected


def test_fractional_values_are_not_silently_truncated():
    from render_lab_tasks_render_kv.client import redis_number

    assert redis_number(1.5) == 1.5
