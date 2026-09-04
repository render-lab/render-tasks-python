"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import binascii
import math
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib import import_module
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.bounded import (
    MAX_BINARY_BYTES,
    MAX_TEXT_BYTES,
    BoundedText,
    assert_json_limit,
    bounded_binary,
    bounded_text,
    validate_byte_limit,
)
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    query,
)

from . import types as t

IDEMPOTENCY_METADATA_KEY = "_render_tasks_idempotency_key"


def iso(value: Any) -> str:
    if isinstance(value, str):
        return value
    if not isinstance(value, datetime):
        value = datetime.fromtimestamp(value / 1000, UTC)
    return str(value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"))


def sandbox(raw: Any) -> t.SandboxDTO:
    return {
        "sandboxId": raw.sandbox_id,
        "templateId": raw.template_id,
        "status": raw.state,
        "startedAt": iso(raw.started_at),
        "endAt": iso(raw.end_at),
        "metadata": raw.metadata or {},
    }


def clamp(value: float) -> int:
    if not math.isfinite(value):
        raise ValueError("Collection limits must be finite numbers.")
    return int(min(max(value, 1), 1000))


def page(returned: int, available: int, limit: int) -> t.BoundedCollection:
    return {
        "returned": returned,
        "available": available,
        "limit": limit,
        "truncated": returned < available,
    }


def empty_text(value: str) -> BoundedText:
    return {
        "text": "",
        "byteCount": len(value.encode()),
        "returnedBytes": 0,
        "maxBytes": 0,
        "truncated": bool(value),
    }


class Port(Protocol):
    async def create_sandbox(self, input: t.CreateSandboxInput) -> t.CreateSandboxResult: ...
    async def get_sandbox(self, input: t.SandboxIdInput) -> t.SandboxDTO: ...
    async def get_sandbox_logs(self, input: t.GetSandboxLogsInput) -> t.GetSandboxLogsResult: ...
    async def get_sandbox_metrics(
        self, input: t.GetSandboxMetricsInput
    ) -> t.GetSandboxMetricsResult: ...
    async def kill_sandbox(self, input: t.SandboxIdInput) -> t.SandboxLifecycleResult: ...
    async def list_files(self, input: t.ListFilesInput) -> t.ListFilesResult: ...
    async def pause_sandbox(self, input: t.PauseSandboxInput) -> t.SandboxLifecycleResult: ...
    async def read_file(self, input: t.ReadFileInput) -> t.ReadFileResult: ...
    async def resume_sandbox(self, input: t.SandboxIdInput) -> t.SandboxLifecycleResult: ...
    async def run_code(self, input: t.RunCodeInput) -> t.RunCodeResult: ...
    async def run_command(self, input: t.RunCommandInput) -> t.RunCommandResult: ...
    async def write_files(self, input: t.WriteFilesInput) -> t.WriteFilesResult: ...


@dataclass(frozen=True)
class Deps:
    e2b: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.sdk: Any = None

    def _sdk(self) -> Any:
        if self.sdk is not None:
            return self.sdk
        # The SDK captures this at import, so verify existing imports too.
        os.environ.setdefault("E2B_CONNECTION_RETRIES", "0")
        connection_retries = import_module("e2b.api").connection_retries
        async_retries = import_module("e2b.api.client_async").connection_retries
        AsyncSandbox = import_module("e2b_code_interpreter").AsyncSandbox

        if connection_retries != 0 or async_retries != 0:
            raise ValueError(
                "Set E2B_CONNECTION_RETRIES=0 before importing the E2B SDK; durable "
                "tasks own retries."
            )
        self.sdk = AsyncSandbox
        return self.sdk

    def _options(self) -> dict[str, Any]:
        key = self.env.get("E2B_API_KEY")
        if not key:
            raise ValueError("E2B_API_KEY is required for the e2b.* tasks.")
        options: dict[str, Any] = {"api_key": key}
        if self.env.get("E2B_API_URL"):
            options["api_url"] = self.env["E2B_API_URL"]
        return options

    async def _connect(self, identifier: str) -> Any:
        options = self._options()
        return await self._sdk().connect(identifier, **options)

    async def create_sandbox(self, input: t.CreateSandboxInput) -> t.CreateSandboxResult:
        key = input.get("idempotencyKey", "")
        if not key.strip():
            raise ValueError(
                "e2b.createSandbox requires a non-empty idempotencyKey so a retried "
                "create can re-find its sandbox."
            )
        options = self._options()
        sdk = self._sdk()
        from e2b import SandboxQuery, SandboxState

        pager = sdk.list(
            query=SandboxQuery(
                metadata={IDEMPOTENCY_METADATA_KEY: key},
                state=[SandboxState.RUNNING, SandboxState.PAUSED],
            ),
            limit=2,
            **options,
        )
        existing = await pager.next_items()
        if existing:
            return {**sandbox(existing[0]), "created": False}
        kwargs = {
            **options,
            **pick(input, "template", "envs"),
            "metadata": {**input.get("metadata", {}), IDEMPOTENCY_METADATA_KEY: key},
        }
        if "timeoutMs" in input:
            kwargs["timeout"] = input["timeoutMs"] / 1000
        if "allowInternetAccess" in input:
            kwargs["allow_internet_access"] = input["allowInternetAccess"]
        created = await sdk.create(**kwargs)
        return {**sandbox(await sdk.get_info(created.sandbox_id, **options)), "created": True}

    async def get_sandbox(self, input: t.SandboxIdInput) -> t.SandboxDTO:
        options = self._options()
        return sandbox(await self._sdk().get_info(input["sandboxId"], **options))

    async def pause_sandbox(self, input: t.PauseSandboxInput) -> t.SandboxLifecycleResult:
        options = self._options()
        changed = await self._sdk().pause(
            input["sandboxId"], keep_memory=input.get("keepMemory", True), **options
        )
        return {"sandboxId": input["sandboxId"], "status": "paused", "changed": changed}

    async def resume_sandbox(self, input: t.SandboxIdInput) -> t.SandboxLifecycleResult:
        await self._connect(input["sandboxId"])
        return {"sandboxId": input["sandboxId"], "status": "running", "changed": True}

    async def kill_sandbox(self, input: t.SandboxIdInput) -> t.SandboxLifecycleResult:
        options = self._options()
        changed = await self._sdk().kill(input["sandboxId"], **options)
        return {"sandboxId": input["sandboxId"], "status": "killed", "changed": changed}

    async def run_command(self, input: t.RunCommandInput) -> t.RunCommandResult:
        maximum = validate_byte_limit(input.get("maxOutputBytes", 65536), MAX_TEXT_BYTES)
        handle = await self._connect(input["sandboxId"])
        try:
            result = await handle.commands.run(
                input["command"],
                **pick(input, "cwd", "envs"),
                timeout=input.get("timeoutMs", 60000) / 1000,
            )
        except Exception as error:
            if not isinstance(getattr(error, "exit_code", None), (int, float)) or not all(
                isinstance(getattr(error, key, None), str) for key in ("stdout", "stderr")
            ):
                raise
            result = error
        return {
            "sandboxId": input["sandboxId"],
            "exitCode": result.exit_code,
            "stdout": bounded_text(result.stdout, maximum),
            "stderr": bounded_text(result.stderr, maximum),
        }

    async def run_code(self, input: t.RunCodeInput) -> t.RunCodeResult:
        maximum = validate_byte_limit(input.get("maxOutputBytes", 65536), MAX_TEXT_BYTES)
        result_cap = validate_byte_limit(input.get("maxResultBytes", 262144), MAX_TEXT_BYTES)
        artifact_cap = validate_byte_limit(input.get("maxArtifactBytes", 524288), MAX_BINARY_BYTES)
        handle = await self._connect(input["sandboxId"])
        raw = await handle.run_code(
            input["code"],
            **pick(input, "language", "envs"),
            timeout=input.get("timeoutMs", 60000) / 1000,
        )
        texts = [r.text for r in raw.results if isinstance(r.text, str)]
        per_result = max(1, result_cap // len(texts)) if texts else result_cap
        results: list[BoundedText] = []
        used = 0
        for text in texts:
            remaining = min(per_result, result_cap - used)
            item = bounded_text(text, remaining) if remaining else empty_text(text)
            used += item["returnedBytes"]
            results.append(item)
        artifacts: list[t.CodeArtifactDTO] = []
        for cell in raw.results:
            encoded = getattr(cell, "png", None) or getattr(cell, "jpeg", None)
            if not isinstance(encoded, str):
                continue
            data = base64.b64decode(encoded, validate=True)
            index = len(artifacts)
            if len(data) > artifact_cap:
                raise ValueError(
                    f"Code artifact {index} is {len(data)} bytes, above the "
                    f"maxArtifactBytes limit of {artifact_cap}. Write it to a "
                    "sandbox file and read it back with e2b.readFile, or use an "
                    "external signed destination."
                )
            artifacts.append(
                {
                    "index": index,
                    "content": bounded_binary(
                        data,
                        "image/png" if getattr(cell, "png", None) is not None else "image/jpeg",
                        artifact_cap,
                    ),
                }
            )
        result: t.RunCodeResult = {
            "sandboxId": input["sandboxId"],
            "executionCount": raw.execution_count,
            "textResults": results,
            "artifacts": artifacts,
            "stdout": bounded_text("".join(raw.logs.stdout), maximum),
            "stderr": bounded_text("".join(raw.logs.stderr), maximum),
            "error": {
                "name": raw.error.name,
                "value": raw.error.value,
                "traceback": bounded_text(raw.error.traceback, maximum),
            }
            if raw.error
            else None,
        }
        assert_json_limit("Code execution", result, 4_000_000)
        return result

    async def write_files(self, input: t.WriteFilesInput) -> t.WriteFilesResult:
        files = input["files"]
        if not 1 <= len(files) <= 100:
            raise ValueError(
                f"e2b.writeFiles accepts between 1 and 100 files, received {len(files)}."
            )
        if len({file["path"] for file in files}) != len(files):
            raise ValueError("e2b.writeFiles rejects duplicate file paths in one call.")
        maximum = validate_byte_limit(input.get("maxTotalBytes", 1048576), MAX_BINARY_BYTES)
        decoded = []
        total = 0
        for file in files:
            if file["encoding"] == "base64":
                try:
                    data = base64.b64decode(file["content"], validate=True)
                    if base64.b64encode(data).decode() != file["content"]:
                        raise ValueError("noncanonical")
                except (ValueError, binascii.Error):
                    raise ValueError(f"File {file['path']} is not canonical base64.") from None
            else:
                data = file["content"].encode()
            total += len(data)
            decoded.append(data)
        if total > maximum:
            raise ValueError(
                f"e2b.writeFiles payload is {total} bytes, above the maxTotalBytes "
                f"limit of {maximum}. Split the write or stage large files individually."
            )
        handle = await self._connect(input["sandboxId"])
        await handle.files.write_files(
            [
                {"path": file["path"], "data": data}
                for file, data in zip(files, decoded, strict=True)
            ]
        )
        return {
            "sandboxId": input["sandboxId"],
            "files": [
                {"path": file["path"], "byteCount": len(data)}
                for file, data in zip(files, decoded, strict=True)
            ],
        }

    async def read_file(self, input: t.ReadFileInput) -> t.ReadFileResult:
        encoding = input.get("encoding", "utf8")
        maximum = validate_byte_limit(
            input.get("maxBytes", 262144),
            MAX_BINARY_BYTES if encoding == "base64" else MAX_TEXT_BYTES,
        )
        handle = await self._connect(input["sandboxId"])
        info = await handle.files.get_info(input["path"])
        if info.size > maximum:
            raise ValueError(
                f"File {input['path']} is {info.size} bytes, above the maxBytes "
                f"limit of {maximum}. Narrow the read, or copy it to an external "
                f"destination and return a reference."
            )
        data = bytearray()
        async with await handle.files.read(input["path"], format="stream") as stream:
            async for chunk in stream:
                if len(data) + len(chunk) > maximum:
                    raise ValueError(
                        f"File {input['path']} grew beyond its {maximum}-byte limit "
                        f"during the read."
                    )
                data.extend(chunk)
        return {
            "sandboxId": input["sandboxId"],
            "path": input["path"],
            "encoding": encoding,
            "content": base64.b64encode(data).decode()
            if encoding == "base64"
            else data.decode("utf-8", errors="replace"),
            "byteCount": len(data),
            "returnedBytes": len(data),
            "maxBytes": maximum,
            "truncated": False,
        }

    async def list_files(self, input: t.ListFilesInput) -> t.ListFilesResult:
        limit = clamp(input.get("limit", 100))
        handle = await self._connect(input["sandboxId"])
        raw = await handle.files.list(input["path"])
        entries: list[t.FileEntryDTO] = []
        for row in raw[:limit]:
            kind = (
                "symlink"
                if getattr(row, "symlink_target", None)
                else {"file": "file", "dir": "directory"}.get(
                    getattr(getattr(row, "type", ""), "value", getattr(row, "type", "")), "other"
                )
            )
            entries.append(
                {
                    "name": row.name,
                    "path": row.path,
                    "type": cast(Any, kind),
                    "size": getattr(row, "size", 0) or 0,
                }
            )
        return {
            "sandboxId": input["sandboxId"],
            "entries": entries,
            "page": page(len(entries), len(raw), limit),
        }

    async def get_sandbox_logs(self, input: t.GetSandboxLogsInput) -> t.GetSandboxLogsResult:
        limit = clamp(input.get("limit", 100))
        maximum = validate_byte_limit(input.get("maxBytes", 262144), MAX_TEXT_BYTES)
        options = self._options()
        api = HttpClient(
            self.http,
            options.get("api_url", "https://api.e2b.app"),
            auth=lambda: {"X-API-Key": options["api_key"]},
            label="E2B logs",
        )
        try:
            raw = await api.call(
                "/v2/sandboxes/"
                + enc(input["sandboxId"])
                + "/logs?"
                + query({**pick(input, "cursor", "direction", "level", "search"), "limit": limit})
            )
        except ApiError as error:
            raise ValueError(f"E2B logs request failed ({error.status})") from None
        per_message = max(1, maximum // limit)
        logs: list[t.SandboxLogDTO] = []
        used = 0
        all_logs = raw.get("logs", [])
        for row in all_logs:
            if used >= maximum:
                break
            message = bounded_text(
                js_string(nullish(row.get("message"), "")), min(per_message, maximum - used)
            )
            used += message["returnedBytes"]
            level = {
                "debug": "debug",
                "warn": "warn",
                "warning": "warn",
                "error": "error",
                "fatal": "error",
            }.get(str(row.get("level", "")).lower(), "info")
            logs.append(
                {
                    "timestamp": iso(row.get("timestamp", 0)),
                    "level": cast(t.LogLevel, level),
                    "message": message,
                    "logger": row.get("logger") if isinstance(row.get("logger"), str) else None,
                }
            )
        return {
            "sandboxId": input["sandboxId"],
            "logs": logs,
            "cursor": raw.get("nextCursor"),
            "page": page(len(logs), len(all_logs), limit),
        }

    async def get_sandbox_metrics(
        self, input: t.GetSandboxMetricsInput
    ) -> t.GetSandboxMetricsResult:
        limit = clamp(input.get("limit", 100))
        options = self._options()
        kwargs = {
            k: datetime.fromisoformat(input[k].replace("Z", "+00:00"))
            for k in ("start", "end")
            if k in input
        }
        raw = await self._sdk().get_metrics(input["sandboxId"], **kwargs, **options)
        metrics: list[t.SandboxMetricDTO] = [
            {
                "timestamp": iso(row.timestamp),
                "cpuUsedPct": row.cpu_used_pct,
                "cpuCount": row.cpu_count,
                "memoryUsedBytes": row.mem_used,
                "memoryTotalBytes": row.mem_total,
                "diskUsedBytes": row.disk_used,
                "diskTotalBytes": row.disk_total,
            }
            for row in raw
        ]
        metrics.sort(key=lambda row: row["timestamp"])
        return {
            "sandboxId": input["sandboxId"],
            "metrics": metrics[:limit],
            "page": page(min(limit, len(metrics)), len(metrics), limit),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(e2b=Client(http))


E2BPort = Port
E2BClient = Client
E2BDeps = Deps
