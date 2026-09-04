"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import math
import os
import re
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Never, Protocol, cast

import httpx
from render_lab_tasks_core.http import (
    ApiError,
    enc,
    js_string,
    loads_json,
    nullish,
    pick,
    query,
)

from . import types as t

PATH = "/api/v2/statements"
TOKEN_TYPES = ("OAUTH", "KEYPAIR_JWT", "PROGRAMMATIC_ACCESS_TOKEN")


def request_id(value: str) -> None:
    if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value):
        raise ValueError(
            f'Snowflake requestId must be a UUID for replay-safe submission; received "{value}".'
        )


def parse(response: httpx.Response) -> Any:
    return loads_json(response.content) if response.content else {}


def fail(response: httpx.Response, method: str, path: str) -> Never:
    if not response.is_success:
        raise ApiError(
            response.status_code,
            f"Snowflake API {method} {path} failed: {response.status_code} {response.text}".strip(),
        )
    raise ValueError(f"Snowflake API {method} {path}: unexpected status {response.status_code}")


def map_results(payload: Any) -> dict[str, Any]:
    meta = payload.get("resultSetMetaData") or {}
    columns = [
        {
            "name": c.get("name") or "",
            "type": c.get("type") or "",
            "nullable": nullish(c.get("nullable"), True),
            "precision": c.get("precision")
            if isinstance(c.get("precision"), (int, float))
            else None,
            "scale": c.get("scale") if isinstance(c.get("scale"), (int, float)) else None,
        }
        for c in meta.get("rowType", [])
    ]
    partitions = [
        {
            "index": i,
            "rowCount": p.get("rowCount", 0),
            "uncompressedSize": p.get("uncompressedSize", 0),
        }
        for i, p in enumerate(meta.get("partitionInfo", []))
    ]
    rows = [
        [None if c is None else js_string(c) for c in row] if isinstance(row, list) else []
        for row in payload.get("data", [])
    ]
    return {"columns": columns, "partitions": partitions, "rows": rows}


def affected_rows(rows: list[list[str | None]]) -> int | None:
    if not rows:
        return None
    counts = [int(c) for c in rows[0] if c is not None and re.fullmatch(r"-?[0-9]+", c)]
    return sum(counts) if counts else None


def quote_identifier(value: str) -> str:
    if not value:
        raise ValueError("Snowflake identifier must not be empty.")
    if "\0" in value:
        raise ValueError("Snowflake identifier must not contain a NUL byte.")
    return '"' + value.replace('"', '""') + '"'


def to_binding(value: str | float | bool | None) -> t.SnowflakeBinding:
    if value is None:
        return {"type": "TEXT", "value": None}
    if isinstance(value, bool):
        return {"type": "BOOLEAN", "value": js_string(value)}
    if isinstance(value, (int, float)):
        if not math.isfinite(value):
            raise ValueError(
                f"Snowflake binding cannot be a non-finite number: {js_string(value)}."
            )
        return {"type": "FIXED" if int(value) == value else "REAL", "value": js_string(value)}
    return {"type": "TEXT", "value": value}


class Port(Protocol):
    async def await_statement(self, input: t.AwaitStatementInput) -> t.StatementStatusResult: ...
    async def cancel_statement(self, input: t.CancelStatementInput) -> t.CancelStatementResult: ...
    async def execute(self, input: t.ExecuteInput) -> t.ExecuteResult: ...
    async def execute_many(self, input: t.ExecuteManyInput) -> t.ExecuteManyResult: ...
    async def get_statement_results(
        self, input: t.GetStatementResultsInput
    ) -> t.StatementResult: ...
    async def get_statement_status(
        self, input: t.GetStatementStatusInput
    ) -> t.StatementStatusResult: ...
    async def insert_rows(self, input: t.InsertRowsInput) -> t.InsertRowsResult: ...
    async def query(self, input: t.QueryInput) -> t.StatementResult: ...
    async def submit_statement(self, input: t.SubmitStatementInput) -> t.StatementRef: ...


@dataclass(frozen=True)
class Deps:
    snowflake: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http

    def _required(self, key: str) -> str:
        value = self.env.get(key)
        if not value:
            raise ValueError(f"{key} is required for the snowflake.* tasks.")
        return value

    async def _request(self, method: str, path: str, body: Any = None) -> httpx.Response:
        base = self._required("SNOWFLAKE_ACCOUNT_URL").rstrip("/")
        token = self._required("SNOWFLAKE_TOKEN")
        kind = self.env.get("SNOWFLAKE_TOKEN_TYPE") or "OAUTH"
        if kind not in TOKEN_TYPES:
            raise ValueError(
                f'SNOWFLAKE_TOKEN_TYPE must be one of {", ".join(TOKEN_TYPES)}; received "{kind}".'
            )
        headers = {
            "authorization": f"Bearer {token}",
            "x-snowflake-authorization-token-type": kind,
            "content-type": "application/json",
            "accept": "application/json",
            "user-agent": "render-lab-tasks-snowflake/0.1.0",
        }
        content = (
            None
            if body is None
            else json.dumps(body, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        )
        read_timeout = 30.0
        if body is not None and body.get("async") is False:
            read_timeout = max(read_timeout, float(body.get("timeout", 45)) + 30)
        return await self.http.request(
            method,
            base + path,
            headers=headers,
            content=content,
            timeout=httpx.Timeout(30, read=read_timeout),
        )

    async def _submit(
        self, input: t.StatementInput, asynchronous: bool, count: int | None = None
    ) -> Any:
        request_id(input["requestId"])
        body: dict[str, Any] = {
            "statement": input["statement"],
            "timeout": nullish(input.get("timeoutSeconds"), 45),
            "async": asynchronous,
        }
        for key in ("database", "schema", "warehouse", "role"):
            value = nullish(input.get(key), self.env.get("SNOWFLAKE_" + key.upper()))
            if value:
                body[key] = value
        if input.get("bindings"):
            body["bindings"] = {str(i + 1): v for i, v in enumerate(input["bindings"])}
        if count is not None:
            body["parameters"] = {"MULTI_STATEMENT_COUNT": count}
        response = await self._request(
            "POST", f"{PATH}?requestId={enc(input['requestId'])}&retry=true", body
        )
        if response.status_code not in (200, 202, 422):
            fail(response, "POST", PATH)
        payload = parse(response)
        if response.status_code == 422:
            raise ValueError(
                (
                    f"Snowflake statement failed ({payload.get('code', 'unknown')}): "
                    f"{payload.get('message', '')}"
                ).strip()
            )
        if response.status_code not in (200, 202):
            fail(response, "POST", PATH)
        handle = nullish(
            payload.get("statementHandle"), (payload.get("statementHandles") or [""])[0]
        )
        ref = {"statementHandle": handle, "requestId": input["requestId"]}
        if count is not None:
            return {
                **ref,
                "statementHandles": payload.get("statementHandles", [handle] if handle else []),
            }
        if response.status_code == 202:
            return {**ref, "status": "running", "affectedRows": None}
        return {**ref, "status": "succeeded", "partition": 0, **map_results(payload)}

    async def submit_statement(self, input: t.SubmitStatementInput) -> t.StatementRef:
        result = await self._submit(input, True)
        return {"statementHandle": result["statementHandle"], "requestId": result["requestId"]}

    async def execute(self, input: t.ExecuteInput) -> t.ExecuteResult:
        result = await self._submit(input, False)
        if "rows" in result:
            return {
                "statementHandle": result["statementHandle"],
                "requestId": result["requestId"],
                "status": "succeeded",
                "affectedRows": affected_rows(result["rows"]),
            }
        return cast(t.ExecuteResult, result)

    async def query(self, input: t.QueryInput) -> t.StatementResult:
        result = await self._submit(input, False)
        if "rows" not in result:
            raise ValueError(
                f"Snowflake query {result['statementHandle']} did not complete synchronously. "
                "Use snowflake.submitStatement + snowflake.awaitStatement + "
                "snowflake.getStatementResults "
                "for statements that exceed the synchronous timeout."
            )
        result["rows"] = result["rows"][: int(nullish(input.get("maxRows"), 10000))]
        return cast(t.StatementResult, result)

    async def execute_many(self, input: t.ExecuteManyInput) -> t.ExecuteManyResult:
        if not input["statements"]:
            raise ValueError("buildMultiStatement requires at least one statement.")
        statements = []
        for i, statement in enumerate(input["statements"]):
            if not statement.strip():
                raise ValueError(f"statement {i} is empty.")
            statements.append(statement.strip())
        submission = {
            **pick(input, "requestId", "timeoutSeconds", "database", "schema", "warehouse", "role"),
            "statement": ";\n".join(statements),
        }
        return cast(
            t.ExecuteManyResult,
            await self._submit(cast(t.StatementInput, submission), False, len(statements)),
        )

    async def insert_rows(self, input: t.InsertRowsInput) -> t.InsertRowsResult:
        if not input["columns"]:
            raise ValueError("buildInsertRows requires at least one column.")
        if not input["rows"]:
            raise ValueError("buildInsertRows requires at least one row.")
        table = quote_identifier(input["table"])
        columns = ", ".join(quote_identifier(c) for c in input["columns"])
        placeholder = "(" + ", ".join("?" for _ in input["columns"]) + ")"
        bindings: list[t.SnowflakeBinding] = []
        for i, row in enumerate(input["rows"]):
            if len(row) != len(input["columns"]):
                suffix = "" if len(row) == 1 else "s"
                raise ValueError(
                    f"row {i} has {len(row)} value{suffix}; expected {len(input['columns'])}"
                )
            bindings.extend(to_binding(cell) for cell in row)
        submission = {
            **pick(input, "requestId", "database", "schema", "warehouse", "role"),
            "statement": (
                f"INSERT INTO {table} ({columns}) VALUES "
                + ", ".join(placeholder for _ in input["rows"])
            ),
            "bindings": bindings,
        }
        result = await self._submit(cast(t.StatementInput, submission), False)
        return {
            "statementHandle": result["statementHandle"],
            "requestId": result["requestId"],
            "insertedRows": affected_rows(result["rows"]) if "rows" in result else None,
        }

    async def get_statement_status(
        self, input: t.GetStatementStatusInput
    ) -> t.StatementStatusResult:
        request_id(input["requestId"])
        path = f"{PATH}/{enc(input['statementHandle'])}"
        response = await self._request("GET", path + "?" + query({"requestId": input["requestId"]}))
        if response.status_code not in (200, 202, 422):
            fail(response, "GET", f"{PATH}/{input['statementHandle']}")
        payload = {} if response.status_code == 200 else parse(response)
        status: t.StatementStatus = (
            "succeeded"
            if response.status_code == 200
            else "running"
            if response.status_code == 202
            else "canceled"
            if str(payload.get("code", "")) in ("000604", "604")
            else "failed"
        )
        return {
            "statementHandle": input["statementHandle"],
            "requestId": input["requestId"],
            "status": status,
            "code": payload.get("code"),
            "message": payload.get("message"),
        }

    async def await_statement(self, input: t.AwaitStatementInput) -> t.StatementStatusResult:
        result = await self.get_statement_status(input)
        if result["status"] == "succeeded":
            return result
        if result["status"] == "running":
            raise ValueError(f"Snowflake statement {input['statementHandle']} is still running.")
        code = f" ({result['code']})" if result["code"] else ""
        message = f": {result['message']}" if result["message"] else ""
        raise ValueError(
            f"Snowflake statement {input['statementHandle']} ended with status "
            f"{result['status']}{code}{message}."
        )

    async def get_statement_results(self, input: t.GetStatementResultsInput) -> t.StatementResult:
        request_id(input["requestId"])
        partition = nullish(input.get("partition"), 0)
        maximum = nullish(input.get("maxBytes"), 3500000)
        path = f"{PATH}/{enc(input['statementHandle'])}"
        response = await self._request(
            "GET", path + "?" + query({"partition": partition, "requestId": input["requestId"]})
        )
        if response.status_code == 202:
            raise ValueError(
                f"Snowflake statement {input['statementHandle']} is still running; "
                "await completion before fetching results."
            )
        if response.status_code == 422:
            payload = parse(response)
            raise ValueError(
                (
                    f"Snowflake statement {input['statementHandle']} did not succeed "
                    f"({payload.get('code', 'unknown')}): {payload.get('message', '')}"
                ).strip()
            )
        if response.status_code != 200:
            fail(response, "GET", path)
        size = len(response.content)
        if size > maximum:
            raise ValueError(
                f"Snowflake result partition is {size} bytes, exceeding maxBytes {maximum}. "
                "Request a smaller partition or lower maxBytes."
            )
        return cast(
            t.StatementResult,
            {
                "statementHandle": input["statementHandle"],
                "requestId": input["requestId"],
                "status": "succeeded",
                "partition": partition,
                **map_results(parse(response)),
            },
        )

    async def cancel_statement(self, input: t.CancelStatementInput) -> t.CancelStatementResult:
        request_id(input["requestId"])
        path = f"{PATH}/{enc(input['statementHandle'])}/cancel"
        response = await self._request(
            "DELETE", path + "?" + query({"requestId": input["requestId"]})
        )
        if response.status_code not in (200, 404, 422) and not response.is_success:
            fail(response, "DELETE", path)
        return {
            "statementHandle": input["statementHandle"],
            "requestId": input["requestId"],
            "canceled": True,
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(snowflake=Client(http))


SnowflakePort = Port
SnowflakeClient = Client
SnowflakeDeps = Deps
