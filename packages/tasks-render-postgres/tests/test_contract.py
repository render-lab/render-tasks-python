import json
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from render_lab_tasks_render_postgres import tasks
from render_lab_tasks_render_postgres.client import Client, Deps
from render_lab_tasks_render_postgres.database import Database, connect_database, json_value

CASES = json.loads(
    (Path(__file__).parents[3] / "scripts/fixtures/batch4-postgres.json").read_text()
)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
async def test_pinned_ts_sql(case, ctx):
    db = AsyncMock()
    db.migration_lock = nullcontext
    for method in ("query", "batch"):
        getattr(db, method).side_effect = [
            s["result"] for s in case["sdk"] if s["method"] == method
        ]
    expected = case["expected"]
    raw = getattr(tasks, case["pythonExport"] + "_impl")
    if "error" in expected:
        with pytest.raises(ValueError) as error:
            await raw(ctx, case["input"], deps=Deps(Client(db)))
        assert str(error.value) == expected["error"]
    else:
        assert await raw(ctx, case["input"], deps=Deps(Client(db))) == expected["output"]
    got = [{"method": c[0], "args": list(c.args)} for c in db.mock_calls]
    wanted = case["expected"]["sdkCalls"]
    # Python supplies an explicit None for an absent optional query parameter.
    for call in got:
        if len(call["args"]) == 2 and call["args"][-1] is None:
            call["args"].pop()
    if case["pythonExport"] == "upsert" and got:
        # Deliberate deviation: all generated identifiers are validated and quoted.
        assert (
            got[0]["args"][0] == 'INSERT INTO "users" ("id", "name") VALUES ($1, $2), ($3, $4) '
            'ON CONFLICT ("id") DO UPDATE SET "name" = EXCLUDED."name"'
        )
        assert got[0]["args"][1] == wanted[0]["args"][1]
    else:
        assert got == wanted


async def test_invalid_upsert_identifier_never_reaches_database():
    db = AsyncMock()
    with pytest.raises(ValueError, match="Invalid SQL identifier"):
        await Client(db).upsert(
            {"table": "users; DROP TABLE users", "rows": [{"id": 1}], "conflictColumns": ["id"]}
        )
    db.query.assert_not_called()


@pytest.mark.parametrize("error", [RuntimeError("broken"), __import__("asyncio").CancelledError()])
async def test_batch_failure_exits_transaction_without_retry(error):
    transaction = AsyncMock()
    transaction.__aexit__.return_value = False
    connection = MagicMock()
    connection.transaction.return_value = transaction
    db = Database(connection)
    db.query = AsyncMock(side_effect=[{"rowCount": 1, "rows": []}, error])
    with pytest.raises(type(error)):
        await db.batch([{"sql": "one"}, {"sql": "two"}, {"sql": "three"}])
    assert db.query.call_count == 2
    assert transaction.__aexit__.call_args.args[0] is type(error)


async def test_driver_parameters_rows_and_cursor_cleanup(monkeypatch):
    from psycopg.types.json import Jsonb
    from render_lab_tasks_render_postgres import database

    cursor = AsyncMock()
    cursor.__aenter__.return_value = cursor
    cursor.description = ["value"]
    cursor.rowcount = 1
    cursor.fetchall.return_value = [{"value": __import__("decimal").Decimal("123.45")}]
    monkeypatch.setattr(database, "AsyncRawCursor", lambda *args, **kwargs: cursor)
    db = Database(MagicMock())
    result = await db.query("SELECT $1::jsonb", [{"hello": "world"}])
    assert result == {"rows": [{"value": "123.45"}], "rowCount": 1}
    assert isinstance(cursor.execute.call_args.args[1][0], Jsonb)
    cursor.__aexit__.assert_awaited_once()


async def test_lazy_credentials():
    with pytest.raises(ValueError, match="DATABASE_URL is required"):
        async with connect_database():
            pass


def test_json_conversion():
    from datetime import date
    from decimal import Decimal
    from uuid import UUID

    assert json_value(
        {
            "decimal": Decimal("1.0001"),
            "date": date(2026, 9, 4),
            "bytes": b"\x01\xff",
            "uuid": UUID(int=0),
        }
    ) == {
        "decimal": "1.0001",
        "date": "2026-09-04",
        "bytes": {"type": "Buffer", "data": [1, 255]},
        "uuid": "00000000-0000-0000-0000-000000000000",
    }
    for value in [float("nan"), float("inf"), object()]:
        with pytest.raises(ValueError):
            json_value(value)


def test_actual_driver_encodes_json_objects_nested_in_sql_arrays():
    from psycopg.adapt import PyFormat, Transformer
    from render_lab_tasks_render_postgres.database import adapt_parameter

    value = [[{"x": 1}, None], [{"x": 2}, {"nested": [1, 2]}]]
    encoded = Transformer().dump_sequence([adapt_parameter(value)], [PyFormat.TEXT])
    assert encoded[0] is not None
    wire = bytes(encoded[0])
    assert b"NULL" in wire and b"nested" in wire
    assert value[0][0] == {"x": 1}  # No mutation of the caller's JSON input.


async def test_migration_locks_before_ledger_and_releases_on_error():
    connection = MagicMock()
    transaction = AsyncMock()
    transaction.__aexit__.return_value = False
    connection.transaction.return_value = transaction
    db = Database(connection)
    db.query = AsyncMock(side_effect=[{}, {}, RuntimeError("no ledger")])
    with pytest.raises(RuntimeError, match="no ledger"):
        await Client(db).migrate({"migrations": []})
    sql = [call.args[0] for call in db.query.await_args_list]
    assert sql[0] == "SET TRANSACTION ISOLATION LEVEL READ COMMITTED"
    assert (
        sql[1]
        == "SELECT pg_advisory_xact_lock(hashtext('render-lab'), hashtext('_render_migrations'))"
    )
    assert sql[2].startswith("CREATE TABLE")
    assert transaction.__aexit__.call_args.args[0] is RuntimeError
