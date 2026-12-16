"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import math
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

from render_lab_tasks_core.http import (
    js_string,
    nullish,
)

from . import types as t
from .database import DatabasePort, connect_database


def compact_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def quote_ident(name: str) -> str:
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]{0,62}", name):
        raise ValueError(
            f'Invalid SQL identifier "{name}": must match '
            "/^[a-zA-Z_][a-zA-Z0-9_]{0,62}$/ "
            "(letters, digits, underscore; not starting with a digit; max 63 chars)."
        )
    return f'"{name}"'


def vector_literal(values: list[float]) -> str:
    if not values or any(
        isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
        for v in values
    ):
        raise ValueError("embedding must be a non-empty array of finite numbers")
    return "[" + ",".join(js_string(v) for v in values) + "]"


class Port(Protocol):
    async def delete_vectors(self, input: t.DeleteVectorsInput) -> t.DeleteVectorsResult: ...
    async def execute(self, input: t.ExecuteInput) -> t.ExecuteResult: ...
    async def migrate(self, input: t.MigrateInput) -> t.MigrateResult: ...
    async def query(self, input: t.QueryInput) -> t.QueryResult: ...
    async def search_vectors(self, input: t.SearchVectorsInput) -> t.SearchVectorsResult: ...
    async def setup_vector_store(
        self, input: t.SetupVectorStoreInput
    ) -> t.SetupVectorStoreResult: ...
    async def transaction(self, input: t.TransactionInput) -> t.TransactionResult: ...
    async def upsert(self, input: t.UpsertInput) -> t.UpsertResult: ...
    async def upsert_vectors(self, input: t.UpsertVectorsInput) -> t.UpsertVectorsResult: ...


@dataclass(frozen=True)
class Deps:
    render_postgres: Port


class Client:
    def __init__(self, db: DatabasePort) -> None:
        self.db = db

    async def query(self, input: t.QueryInput) -> t.QueryResult:
        return await self.db.query(input["sql"], input.get("params"))

    async def execute(self, input: t.ExecuteInput) -> t.ExecuteResult:
        result = await self.db.query(input["sql"], input.get("params"))
        return {"rowCount": result["rowCount"]}

    async def transaction(self, input: t.TransactionInput) -> t.TransactionResult:
        return await self.db.batch(input["statements"])

    async def upsert(self, input: t.UpsertInput) -> t.UpsertResult:
        if not input["rows"] or not input["rows"][0]:
            return {"rowCount": 0}
        columns = list(input["rows"][0])
        table = quote_ident(input["table"])
        quoted = {column: quote_ident(column) for column in columns}
        values: list[Any] = []
        tuples = []
        for row in input["rows"]:
            placeholders = []
            for column in columns:
                values.append(row.get(column))
                placeholders.append(f"${len(values)}")
            tuples.append("(" + ", ".join(placeholders) + ")")
        updates = input.get(
            "updateColumns", [c for c in columns if c not in input["conflictColumns"]]
        )
        conflict = "(" + ", ".join(quote_ident(c) for c in input["conflictColumns"]) + ")"
        action = (
            "DO NOTHING"
            if not updates
            else "DO UPDATE SET "
            + ", ".join(f"{quote_ident(c)} = EXCLUDED.{quote_ident(c)}" for c in updates)
        )
        sql = (
            f"INSERT INTO {table} ({', '.join(quoted.values())}) "
            f"VALUES {', '.join(tuples)} ON CONFLICT {conflict} {action}"
        )
        return {"rowCount": (await self.db.query(sql, values))["rowCount"]}

    async def migrate(self, input: t.MigrateInput) -> t.MigrateResult:
        async with self.db.migration_lock():
            return await self._apply_pending(input)

    async def _apply_pending(self, input: t.MigrateInput) -> t.MigrateResult:
        await self.db.query(
            "CREATE TABLE IF NOT EXISTS _render_migrations "
            "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        rows = (await self.db.query("SELECT name FROM _render_migrations"))["rows"]
        applied = {str(r["name"]) for r in rows}
        pending = [m for m in input["migrations"] if m["name"] not in applied]
        if not pending:
            return {"applied": []}
        statements: list[t.Statement] = []
        for migration in pending:
            statements.extend(
                [
                    {"sql": migration["sql"]},
                    {
                        "sql": "INSERT INTO _render_migrations (name) VALUES ($1)",
                        "params": [migration["name"]],
                    },
                ]
            )
        await self.db.batch(statements)
        return {"applied": [m["name"] for m in pending]}

    async def setup_vector_store(self, input: t.SetupVectorStoreInput) -> t.SetupVectorStoreResult:
        table = quote_ident(input["table"])
        dims = input["dimensions"]
        if (
            isinstance(dims, bool)
            or not math.isfinite(dims)
            or int(dims) != dims
            or not 1 <= dims <= 16000
        ):
            raise ValueError(
                f"dimensions must be an integer between 1 and 16000 (pgvector's limit), got {dims}"
            )
        index = nullish(input.get("index"), "hnsw")
        if index not in ("hnsw", "ivfflat", "none"):
            raise ValueError(f'index must be "hnsw", "ivfflat", or "none", got "{index}"')
        index_name = quote_ident(input["table"][:49] + "_embedding_idx")

        async def exists(quoted: str) -> bool:
            rows = (await self.db.query("SELECT to_regclass($1) AS r", [quoted]))["rows"]
            return bool(rows and rows[0].get("r") is not None)

        await self.db.query("CREATE EXTENSION IF NOT EXISTS vector")
        table_existed = await exists(table)
        await self.db.query(
            f"CREATE TABLE IF NOT EXISTS {table} ("
            "id text PRIMARY KEY, content text, metadata jsonb, "
            f"embedding vector({int(dims)}) NOT NULL, "
            "created_at timestamptz NOT NULL DEFAULT now(), "
            "updated_at timestamptz NOT NULL DEFAULT now())"
        )
        index_created = False
        if index != "none":
            index_existed = await exists(index_name)
            await self.db.query(
                f"CREATE INDEX IF NOT EXISTS {index_name} ON {table} "
                f"USING {index} (embedding vector_cosine_ops)"
            )
            index_created = not index_existed
        return {
            "table": input["table"],
            "extensionReady": True,
            "tableCreated": not table_existed,
            "indexCreated": index_created,
        }

    async def upsert_vectors(self, input: t.UpsertVectorsInput) -> t.UpsertVectorsResult:
        table = quote_ident(input["table"])
        if not input["rows"]:
            return {"table": input["table"], "upserted": 0}
        literals = [vector_literal(r["embedding"]) for r in input["rows"]]
        sql = (
            f"INSERT INTO {table} (id, content, metadata, embedding, updated_at) "
            "VALUES ($1, $2, $3::jsonb, $4::vector, now()) "
            "ON CONFLICT (id) DO UPDATE SET "
            "content = EXCLUDED.content, metadata = EXCLUDED.metadata, "
            "embedding = EXCLUDED.embedding, updated_at = now()"
        )
        statements: list[t.Statement] = [
            {"sql": sql, "params": [r["id"], r.get("content"), r.get("metadata"), literal]}
            for r, literal in zip(input["rows"], literals, strict=True)
        ]
        counts = (await self.db.batch(statements))["rowCounts"]
        return {"table": input["table"], "upserted": sum(counts)}

    async def search_vectors(self, input: t.SearchVectorsInput) -> t.SearchVectorsResult:
        table = quote_ident(input["table"])
        literal = vector_literal(input["embedding"])
        limit = min(max(math.floor(nullish(input.get("limit"), 10)), 1), 1000)
        serialized_filter = None
        if "filter" in input:
            if not input["filter"]:
                raise ValueError(
                    "searchVectors: `filter` must contain at least one defined value "
                    "(an empty filter would match every row — omit `filter` to search unfiltered)"
                )
            serialized_filter = compact_json(input["filter"])
        sql = (
            "SELECT id, content, metadata, 1 - (embedding <=> $1::vector) AS similarity "
            f"FROM {table} WHERE ($2::jsonb IS NULL OR metadata @> $2::jsonb) "
            "AND ($3::float8 IS NULL OR (embedding <=> $1::vector) <= $3) "
            "ORDER BY embedding <=> $1::vector LIMIT $4"
        )
        rows = (
            await self.db.query(sql, [literal, serialized_filter, input.get("maxDistance"), limit])
        )["rows"]
        return {"rows": cast(list[t.VectorSearchRow], rows)}

    async def delete_vectors(self, input: t.DeleteVectorsInput) -> t.DeleteVectorsResult:
        table = quote_ident(input["table"])
        if ("ids" in input) == ("filter" in input):
            raise ValueError("deleteVectors requires exactly one of `ids` or `filter`")
        if "ids" in input:
            if not input["ids"]:
                raise ValueError("deleteVectors: `ids` must be non-empty")
            result = await self.db.query(f"DELETE FROM {table} WHERE id = ANY($1)", [input["ids"]])
        else:
            if not input["filter"]:
                raise ValueError(
                    "deleteVectors: `filter` must contain at least one defined value "
                    "(an empty filter would delete every row)"
                )
            result = await self.db.query(
                f"DELETE FROM {table} WHERE metadata @> $1::jsonb", [compact_json(input["filter"])]
            )
        return {"table": input["table"], "deleted": result["rowCount"]}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with connect_database() as db:
            yield Deps(render_postgres=Client(db))


RenderPostgresPort = Port
RenderPostgresClient = Client
RenderPostgresDeps = Deps
