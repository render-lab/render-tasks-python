"""Async PostgreSQL driver with native $1 placeholders and explicit transactions."""

from __future__ import annotations

import math
import os
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from psycopg import AsyncConnection, AsyncRawCursor
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from . import types as t


class DatabasePort(Protocol):
    def migration_lock(self) -> AbstractAsyncContextManager[None]: ...
    async def query(self, sql: str, params: list[Any] | None = None) -> t.QueryResult: ...
    async def batch(self, statements: list[t.Statement]) -> t.TransactionResult: ...


def json_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(
                "Postgres returned a non-finite number that cannot cross a JSON boundary"
            )
        return value
    if isinstance(value, (Decimal, UUID)):
        return str(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray, memoryview)):
        return {"type": "Buffer", "data": list(bytes(value))}
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    raise ValueError(f"Postgres returned an unsupported JSON value of type {type(value).__name__}")


def adapt_parameter(value: Any) -> Any:
    if isinstance(value, dict):
        return Jsonb(value)
    if isinstance(value, list):
        return [adapt_parameter(item) for item in value]
    return value


class Database:
    def __init__(self, connection: AsyncConnection[dict[str, Any]]) -> None:
        self.connection = connection

    async def query(self, sql: str, params: list[Any] | None = None) -> t.QueryResult:
        adapted = None if params is None else [adapt_parameter(v) for v in params]
        async with AsyncRawCursor(self.connection, row_factory=dict_row) as cursor:
            await cursor.execute(sql, adapted)
            rows = await cursor.fetchall() if cursor.description else []
            return {"rows": [json_value(row) for row in rows], "rowCount": max(cursor.rowcount, 0)}

    @asynccontextmanager
    async def migration_lock(self) -> AsyncIterator[None]:
        # Match the TypeScript lock key before the ledger itself exists.
        async with self.connection.transaction():
            await self.query("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
            await self.query(
                "SELECT pg_advisory_xact_lock(hashtext('render-lab'), "
                "hashtext('_render_migrations'))"
            )
            yield

    async def batch(self, statements: list[t.Statement]) -> t.TransactionResult:
        async with self.connection.transaction():
            counts = [(await self.query(s["sql"], s.get("params")))["rowCount"] for s in statements]
        return {"rowCounts": counts}


@asynccontextmanager
async def connect_database() -> AsyncIterator[Database]:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise ValueError(
            "DATABASE_URL is required for the render-postgres tasks "
            "(postgres.query, execute, upsert, transaction, migrate). "
            "Render injects it for a linked Postgres instance, reachable over the private network."
        )
    options: dict[str, Any] = {}
    ssl_mode = os.environ.get("DATABASE_SSL")
    if ssl_mode in ("true", "require"):
        options["sslmode"] = "verify-full"
        options["sslrootcert"] = "system"
    elif ssl_mode == "no-verify":
        options["sslmode"] = "require"
    async with await AsyncConnection.connect(
        url, autocommit=True, row_factory=dict_row, connect_timeout=30, **options
    ) as connection:
        yield Database(connection)
