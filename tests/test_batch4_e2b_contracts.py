"""Task and SDK-call parity against independently executed TypeScript fixtures."""

import importlib
import json
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

FIXTURES = json.loads((Path(__file__).parents[1] / "scripts/fixtures/batch4-e2b.json").read_text())

NAMES = {
    "sandboxId": "sandbox_id",
    "templateId": "template_id",
    "startedAt": "started_at",
    "endAt": "end_at",
    "executionCount": "execution_count",
    "exitCode": "exit_code",
    "symlinkTarget": "symlink_target",
    "cpuUsedPct": "cpu_used_pct",
    "cpuCount": "cpu_count",
    "memUsed": "mem_used",
    "memTotal": "mem_total",
    "diskUsed": "disk_used",
    "diskTotal": "disk_total",
}


def hydrate(value, key=None):
    if isinstance(value, list):
        return [hydrate(v) for v in value]
    if isinstance(value, dict):
        if "$date" in value:
            return datetime.fromisoformat(value["$date"].replace("Z", "+00:00"))
        if key == "metadata":
            return value
        fields = {NAMES.get(k, k): hydrate(v, k) for k, v in value.items()}
        if "results" in fields:
            fields.setdefault("error", None)
            fields.setdefault("execution_count", None)
            for cell in fields["results"]:
                for k in ("text", "png", "jpeg"):
                    if not hasattr(cell, k):
                        setattr(cell, k, None)
        return SimpleNamespace(**fields)
    return value


def options(kwargs):
    names = {
        "api_key": "apiKey",
        "api_url": "apiUrl",
        "allow_internet_access": "allowInternetAccess",
        "keep_memory": "keepMemory",
    }
    result = {names.get(k, k): v for k, v in kwargs.items()}
    if "timeout" in result:
        result["timeoutMs"] = result.pop("timeout") * 1000
    for key in ("start", "end"):
        if key in result:
            result[key] = result[key].isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return result


@pytest.mark.parametrize("case", FIXTURES, ids=lambda c: c["id"])
async def test_e2b_source_contract(case, monkeypatch):
    monkeypatch.setenv("E2B_CONNECTION_RETRIES", "0")
    from render_lab_tasks_e2b.client import Client, Deps

    expected_calls = list(case["expected"]["sdkCalls"])
    supplied = list(case["sdk"])
    requests = list(case["expected"]["requests"])
    responses = list(case["responses"])

    def invoke(method, args):
        expected = expected_calls.pop(0)
        raw = supplied.pop(0)
        assert method == expected["method"] == raw["method"]
        assert args == expected["args"]
        if "error" in raw:
            error = RuntimeError(raw["error"]["message"])
            for k, v in raw["error"].items():
                setattr(error, NAMES.get(k, k), v)
            raise error
        return hydrate(raw["result"])

    class Files:
        async def write_files(self, files):
            encoded = []
            for file, original in zip(files, case["input"]["files"], strict=True):
                data = file["data"]
                encoded.append(
                    {
                        "path": file["path"],
                        "data": data.decode()
                        if original["encoding"] == "utf8"
                        else {"type": "Buffer", "data": list(data)},
                    }
                )
            return invoke("sandbox.files.writeFiles", [encoded])

        async def get_info(self, path):
            return invoke("sandbox.files.getInfo", [path])

        async def read(self, path, *, format):
            assert format == "stream"
            # Python reuses the existing handle and reads a bounded stream.
            invoke("connect", [case["input"]["sandboxId"], {"apiKey": "fixture"}])
            value = invoke("sandbox.files.read", [path, {"format": "text"}])

            class Stream:
                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    pass

                def __aiter__(self):
                    return self.generate()

                async def generate(self):
                    yield value.encode()

            return Stream()

        async def list(self, path):
            return invoke("sandbox.files.list", [path])

    class Commands:
        async def run(self, command, **kwargs):
            return invoke("sandbox.commands.run", [command, options(kwargs)])

    class Handle:
        files = Files()
        commands = Commands()

        async def run_code(self, code, **kwargs):
            return invoke("sandbox.runCode", [code, options(kwargs)])

    class SDK:
        def list(self, *, query, limit, **kwargs):
            args = [
                {
                    **options(kwargs),
                    "query": {"metadata": query.metadata, "state": query.state},
                    "limit": limit,
                }
            ]

            class Pager:
                async def next_items(self):
                    return invoke("list", args)

            return Pager()

        async def create(self, **kwargs):
            return invoke("create", [options(kwargs)])

        async def get_info(self, identifier, **kwargs):
            return invoke("getInfo", [identifier, options(kwargs)])

        async def pause(self, identifier, **kwargs):
            return invoke("pause", [identifier, options(kwargs)])

        async def kill(self, identifier, **kwargs):
            return invoke("kill", [identifier, options(kwargs)])

        async def get_metrics(self, identifier, **kwargs):
            return invoke("getMetrics", [identifier, options(kwargs)])

        async def connect(self, identifier, **kwargs):
            invoke("connect", [identifier, options(kwargs)])
            return Handle()

    async def http_handler(request):
        want = requests.pop(0)
        response = responses.pop(0)
        assert str(request.url) == want["url"]
        for key, value in want["headers"].items():
            assert request.headers[key] == value
        return httpx.Response(200, json=response["json"])

    async with httpx.AsyncClient(transport=httpx.MockTransport(http_handler)) as http:
        client = Client(http, {"E2B_API_KEY": "fixture"})
        client.sdk = SDK()
        task = getattr(
            importlib.import_module("render_lab_tasks_e2b.tasks"), case["pythonExport"] + "_impl"
        )
        if "error" in case["expected"]:
            with pytest.raises(ValueError) as error:
                await task(None, case["input"], deps=Deps(e2b=client))
            assert str(error.value) == case["expected"]["error"]
        else:
            result = await task(None, case["input"], deps=Deps(e2b=client))
            assert result == case["expected"]["output"]
            json.dumps(result, allow_nan=False)
    assert not expected_calls and not supplied and not responses and not requests


async def test_read_rejects_growth_and_closes_stream():
    from render_lab_tasks_e2b.client import Client

    closed = []

    class Stream:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            closed.append(True)

        def __aiter__(self):
            return self.generate()

        async def generate(self):
            yield b"123"
            yield b"456"
            pytest.fail("must stop after overflow")

    class Files:
        async def get_info(self, path):
            return SimpleNamespace(size=3)

        async def read(self, path, **kwargs):
            return Stream()

    class SDK:
        async def connect(self, *args, **kwargs):
            return SimpleNamespace(files=Files())

    async with httpx.AsyncClient() as http:
        client = Client(http, {"E2B_API_KEY": "fixture"})
        client.sdk = SDK()
        with pytest.raises(ValueError, match="grew beyond"):
            await client.read_file({"sandboxId": "s1", "path": "/a", "maxBytes": 4})
    assert closed == [True]


def test_default_sdk_disables_connection_retries_in_fresh_process():
    import os
    import subprocess
    import sys

    environment = dict(os.environ)
    environment.pop("E2B_CONNECTION_RETRIES", None)
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import httpx
from render_lab_tasks_e2b.client import Client
sdk = Client(httpx.AsyncClient(), {}). _sdk()
from e2b.api.client_async import connection_retries
assert connection_retries == 0
assert sdk.__name__ == 'AsyncSandbox'
""",
        ],
        env=environment,
        check=True,
    )


def test_existing_sdk_with_retries_requires_explicit_configuration():
    import os
    import subprocess
    import sys

    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import e2b_code_interpreter
import httpx
from render_lab_tasks_e2b.client import Client
try:
    Client(httpx.AsyncClient(), {})._sdk()
except ValueError as error:
    assert 'E2B_CONNECTION_RETRIES=0' in str(error)
else:
    raise AssertionError('must reject SDK imported with retries')
""",
        ],
        env={**os.environ, "E2B_CONNECTION_RETRIES": "3"},
        check=True,
    )


async def test_list_files_maps_actual_sdk_enums():
    from unittest.mock import AsyncMock

    from e2b.sandbox.filesystem.filesystem import EntryInfo, FileType
    from render_lab_tasks_e2b.client import Client

    rows = [
        EntryInfo(
            name=kind.value,
            type=kind,
            path="/" + kind.value,
            size=1,
            mode=0,
            permissions="",
            owner="",
            group="",
            modified_time=datetime.now(),
        )
        for kind in (FileType.FILE, FileType.DIR)
    ]
    async with httpx.AsyncClient() as http:
        client = Client(http, {"E2B_API_KEY": "fixture"})
        client.sdk = SimpleNamespace(
            connect=AsyncMock(
                return_value=SimpleNamespace(
                    files=SimpleNamespace(list=AsyncMock(return_value=rows))
                )
            )
        )
        result = await client.list_files({"sandboxId": "s1", "path": "/"})
    assert [item["type"] for item in result["entries"]] == ["file", "directory"]
