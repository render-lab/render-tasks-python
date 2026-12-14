"""Shared Slack behavior contract, also executed by the TypeScript CI suite."""

import base64
import hashlib
import importlib
import json
from email.parser import BytesParser
from email.policy import default
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

import httpx
import pytest

FIXTURES = json.loads((Path(__file__).parents[1] / "contracts/slack.json").read_text())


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
async def test_shared_contract(case):
    pack = case["task"].split(".")[0]
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    tasks = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    responses = list(case["responses"])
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
        env = case["environment"]
        client = module.SlackWebAPI(http, env)
        deps = module.SlackDeps(
            slack=module.SlackWebhook(http, env),
            web=client if env.get("SLACK_BOT_TOKEN") else None,
        )
        raw = getattr(tasks, case["pythonExport"] + "_impl")
        expected = case["expected"]
        args = [None] if case.get("noInput") else [None, case["input"]]
        if "error" in expected or "errorContains" in expected:
            with pytest.raises((RuntimeError, ValueError)) as error:
                await raw(*args, deps=deps)
            if "errorContains" in expected:
                assert all(part in str(error.value) for part in expected["errorContains"])
            else:
                assert str(error.value) == expected["error"]
        else:
            result = await raw(*args, deps=deps)
            assert result == expected["output"]
            json.dumps(result, allow_nan=False)
    assert not responses
    retry = tasks.app._registry.get_task(case["task"]).options.retry
    assert {
        "maxRetries": retry.max_retries,
        "waitDurationMs": retry.wait_duration_ms,
        "backoffScaling": retry.backoff_scaling,
    } == expected["retry"]
    expected_requests = expected["requests"]
    assert len(calls) == len(expected_requests)
    for got, want in zip(calls, expected_requests, strict=True):
        assert got.method == want["method"]
        assert normalized_url(str(got.url)) == normalized_url(want["url"])
        for key, value in want["headers"].items():
            assert got.headers.get(key) == value
        if not want["headers"].get("authorization"):
            assert "authorization" not in got.headers
        wanted_body = want.get("body")
        if (
            isinstance(wanted_body, list)
            and wanted_body
            and isinstance(wanted_body[0], dict)
            and "name" in wanted_body[0]
        ):
            wanted_body = sorted(wanted_body, key=lambda p: p["name"])
        actual_body = request_body(got)
        if got.headers.get("content-type", "").startswith(
            "application/x-www-form-urlencoded"
        ) and isinstance(wanted_body, str):
            assert sorted(parse_qsl(actual_body)) == sorted(parse_qsl(wanted_body))
        else:
            assert actual_body == wanted_body


def test_shared_fixture_revision_and_task_coverage():
    from render_lab_tasks_slack.tasks import app

    root = Path(__file__).parents[1]
    parity = json.loads((root / "parity.json").read_text())
    slack = next(
        p for p in parity["packages"] if p["pythonDistribution"] == "render-lab-tasks-slack"
    )
    contract = slack["sharedContract"]
    assert hashlib.sha256((root / contract["path"]).read_bytes()).hexdigest() == contract["sha256"]
    assert {case["task"] for case in FIXTURES} == set(app._registry.get_task_names())
