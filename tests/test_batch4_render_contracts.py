"""Behavioral fixtures executed independently against the pinned TypeScript source."""

import base64
import importlib
import json
from datetime import UTC, datetime
from email.parser import BytesParser
from email.policy import default
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

import httpx
import pytest

FIXTURES = json.loads(
    (Path(__file__).parents[1] / "scripts/fixtures/batch4-render.json").read_text()
)
ENV = FIXTURES[0]["environment"]


def normalized_url(value):
    url = urlsplit(str(httpx.URL(value)))
    return (
        url.scheme,
        url.netloc,
        unquote(url.path),
        sorted(parse_qsl(url.query, keep_blank_values=True)),
    )


def request_body(request):
    if not request.content:
        return None
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        message = BytesParser(policy=default).parsebytes(
            ("Content-Type: " + request.headers["content-type"] + "\r\n\r\n").encode()
            + request.content
        )
        parts = []
        for part in message.iter_parts():
            item = {"name": part.get_param("name", header="content-disposition")}
            filename = part.get_filename()
            if filename is None:
                item["value"] = part.get_payload(decode=True).decode()
            else:
                item.update(
                    filename=filename,
                    contentType=part.get_content_type(),
                    base64=base64.b64encode(part.get_payload(decode=True)).decode(),
                )
            parts.append(item)
        return sorted(parts, key=lambda p: p["name"])
    try:
        return json.loads(request.content)
    except (ValueError, UnicodeError):
        return request.content.decode()


@pytest.mark.parametrize("case", FIXTURES, ids=lambda c: c["id"])
async def test_ts_contract(case):
    pack = case["task"].split(".")[0]
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    tasks = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    responses = list(case.get("pythonResponses", case["responses"]))
    calls = []

    async def handle(request):
        assert responses, f"Unexpected request: {request.method} {request.url}"
        spec = responses.pop(0)
        calls.append(request)
        args = {"json": spec["json"]} if "json" in spec else {"text": spec.get("text", "")}
        response = httpx.Response(spec.get("status", 200), headers=spec.get("headers", {}), **args)
        for key in ("content-length", "content-type"):
            if key not in spec.get("headers", {}):
                response.headers.pop(key, None)
        return response

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = module.Client(http, {**ENV, **case.get("environment", {})})
        if pack in ("langsmith", "zendesk"):
            client.now = lambda: datetime(2026, 9, 4, tzinfo=UTC)
        deps = module.Deps(**{pack: client})
        raw = getattr(tasks, case["pythonExport"] + "_impl")
        expected = case.get("pythonExpected", case["expected"])

        class Context:
            async def run(self, task, input):
                assert task.name == "render.ensureService"
                return await tasks.ensure_service_impl(self, input, deps=deps)

        args = [Context(), case["input"]]
        if "error" in expected:
            with pytest.raises((RuntimeError, ValueError)) as error:
                await raw(*args, deps=deps)
            assert str(error.value) == expected["error"]
        else:
            result = await raw(*args, deps=deps)
            assert result == expected["output"]
            json.dumps(result, allow_nan=False)
    assert not responses
    # SDK-backed tasks have separately specified HTTP translation fixtures.
    expected_requests = case.get("pythonRequests", case["expected"]["requests"])
    assert len(calls) == len(expected_requests)
    for got, want in zip(calls, expected_requests, strict=True):
        assert got.method == want["method"]
        assert normalized_url(str(got.url)) == normalized_url(want["url"])
        for key, value in want["headers"].items():
            assert got.headers.get(key) == value
        wanted_body = want.get("body")
        if (
            isinstance(wanted_body, list)
            and wanted_body
            and isinstance(wanted_body[0], dict)
            and "base64" in wanted_body[0]
        ):
            wanted_body = sorted(wanted_body, key=lambda p: p["name"])
        assert request_body(got) == wanted_body


async def test_diagnostics_exact_fit_does_not_add_separator():
    from render_lab_tasks_render.client import Client

    async def handle(request):
        if request.url.path.endswith("/logs"):
            return httpx.Response(200, json={"logs": [{"message": "abc"}, {"message": "def"}]})
        return httpx.Response(200, json={"id": "d1", "status": "live"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        result = await Client(http, ENV).get_deploy_diagnostics(
            {"serviceId": "s1", "deployId": "d1", "ownerId": "owner", "maxBytes": 3}
        )
    assert [line["message"] for line in result["logs"]] == ["abc"]
    assert result["truncated"] is True


@pytest.mark.parametrize("initial_id", ["d1", None])
async def test_provision_injected_creation_never_dispatches_production(initial_id):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from render_lab_tasks_render.client import Deps
    from render_lab_tasks_render.provision_service import provision_service_impl

    ensured = {"service": {"id": "s1"}, "deployId": initial_id, "created": True}
    ensure = AsyncMock(return_value=ensured)
    port = SimpleNamespace(
        get_latest_deploy_id=AsyncMock(return_value="d1"),
        await_deploy=AsyncMock(return_value={"status": "live", "live": True}),
    )
    context = SimpleNamespace(
        run=AsyncMock(side_effect=AssertionError("must use injected creation"))
    )
    result = await provision_service_impl(
        context,
        {
            "type": "web_service",
            "name": "app",
            "repo": "repo",
            "runtime": "python",
            "startCommand": "run",
        },
        deps=Deps(render=port, ensure_service=ensure),
    )
    assert result["live"] is True
    assert result["deployId"] == "d1"
    if initial_id is None:
        port.get_latest_deploy_id.assert_awaited_once_with("s1")
    else:
        port.get_latest_deploy_id.assert_not_awaited()
    ensure.assert_awaited_once()
    context.run.assert_not_called()


@pytest.mark.parametrize("initial_id", ["d1", None])
async def test_provision_dispatches_ensure_and_read_only_wait(initial_id):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    module = importlib.import_module("render_lab_tasks_render.provision_service")

    ensured = {"service": {"id": "s1"}, "deployId": initial_id, "created": True}
    results = (
        [ensured] + (["d1"] if initial_id is None else []) + [{"status": "live", "live": True}]
    )
    context = SimpleNamespace(run=AsyncMock(side_effect=results))
    input = {
        "type": "web_service",
        "name": "app",
        "repo": "repo",
        "runtime": "python",
        "startCommand": "run",
    }
    await module.provision_service_impl(context, input)
    assert context.run.await_args_list[0].args == (module.ensure_service, input)
    if initial_id is None:
        assert context.run.await_args_list[1].args == (
            module.await_initial_deploy_id,
            {"serviceId": "s1"},
        )
    assert context.run.await_args_list[-1].args == (
        module.await_deploy,
        {"serviceId": "s1", "deployId": "d1", "returnOnFailure": True},
    )
    assert context.run.await_count == (3 if initial_id is None else 2)


async def test_initial_id_reads_once_per_attempt_until_available():
    from render_lab_tasks_core.http import ApiError
    from render_lab_tasks_render.await_initial_deploy_id import await_initial_deploy_id_impl
    from render_lab_tasks_render.client import Client, Deps

    replies = iter(
        [
            httpx.Response(200, json=[]),
            httpx.Response(503, json={"message": "unavailable"}),
            httpx.Response(200, json=[{"deploy": {"id": "d2"}}]),
        ]
    )
    calls = []

    async def handle(request):
        calls.append(request)
        assert request.method == "GET"
        assert request.url.path == "/v1/services/s1/deploys"
        assert request.url.params["limit"] == "1"
        return next(replies)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        deps = Deps(render=Client(http, {"RENDER_API_KEY": "test"}))

        async def lookup():
            return await await_initial_deploy_id_impl(None, {"serviceId": "s1"}, deps=deps)

        with pytest.raises(ValueError, match="no deploy yet"):
            await lookup()
        assert len(calls) == 1
        with pytest.raises(ApiError, match="503"):
            await lookup()
        assert len(calls) == 2
        assert await lookup() == "d2"
        assert len(calls) == 3
