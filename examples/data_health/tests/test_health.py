from unittest.mock import AsyncMock

import pytest

from examples.data_health.main import app


async def test_three_durable_reads():
    ctx = AsyncMock()
    ctx.run.side_effect = [
        {"value": "present"},
        {"rows": [{"ready": 1}], "rowCount": 1},
        {"rows": [["1"]]},
    ]
    result = await app._registry.get_task("data.health").func(
        ctx, {"key": "probe", "requestId": "request"}
    )
    assert result == {"keyPresent": True, "postgresReady": True, "snowflakeReady": True}
    assert [c.args[0].name for c in ctx.run.call_args_list] == [
        "kv.get",
        "postgres.query",
        "snowflake.query",
    ]
    assert ctx.run.call_args_list[-1].args[1]["requestId"] == "request"


async def test_failure_does_not_hide_connectivity_error():
    ctx = AsyncMock()
    ctx.run.side_effect = [{"value": None}, RuntimeError("database unavailable")]
    with pytest.raises(RuntimeError, match="unavailable"):
        await app._registry.get_task("data.health").func(
            ctx, {"key": "probe", "requestId": "request"}
        )
    assert ctx.run.call_count == 2


async def test_empty_results_are_not_ready():
    ctx = AsyncMock()
    ctx.run.side_effect = [{"value": None}, {"rows": [], "rowCount": 0}, {"rows": []}]
    result = await app._registry.get_task("data.health").func(
        ctx, {"key": "probe", "requestId": "request"}
    )
    assert not any(result.values())
