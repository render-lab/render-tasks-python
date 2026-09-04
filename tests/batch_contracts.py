"""Shared harness for golden fixtures evaluated against the actual TS source."""

import importlib
import json
import re
from email import policy
from email.parser import BytesParser
from pathlib import Path

import httpx
import pytest

FIXTURES = json.loads((Path(__file__).parents[1] / "scripts/fixtures/batch1.json").read_text())
ENV = FIXTURES[0]["environment"]


def fixtures(pack):
    return [pytest.param(c, id=c["id"]) for c in FIXTURES if c["task"].startswith(pack + ".")]


def snake(name):
    return re.sub(
        r"([a-z0-9])([A-Z])", r"\1_\2", re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    ).lower()


def linear_response(case, index):
    operation = case["task"].split(".")[1]
    result = case["sdk"][index]["result"]
    if operation == "listCycleIssues":
        return {"data": {"cycle" if case["input"].get("cycleId") else "team": result}}
    key = {
        "createIssue": "issueCreate",
        "moveIssue": "issueUpdate",
        "commentOnIssue": "commentCreate",
        "linkPR": "attachmentLinkURL",
        "getIssue": "issue",
        "searchIssues": "issues",
        "assignIssue": "issueUpdate",
        "setPriority": "issueUpdate",
        "listTeams": "teams",
        "createProject": "projectCreate",
        "addLabel": "issue" if index == 0 else "issueUpdate",
    }[operation]
    return {"data": {key: result}}


def normalize_multipart(value):
    if isinstance(value, str):
        return re.sub(r"----renderTasksJira[0-9a-f]+", "BOUNDARY", value)
    return value


async def check_fixture(case, ctx, monkeypatch):
    pack, operation = case["task"].split(".")
    client = importlib.import_module(f"render_lab_tasks_{pack}.client")
    tasks = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    if pack == "hubspot":
        monkeypatch.setattr(client, "now_iso", lambda: "2026-09-04T00:00:00.000Z")
    calls = []
    expected_result = case.get("pythonExpected", case["expected"])

    async def handle(request):
        index = len(calls)
        calls.append(request)
        if case.get("sdk"):
            response = (
                linear_response(case, index) if pack == "linear" else case["sdk"][index]["result"]
            )
            return httpx.Response(200, json=response)
        spec = case["responses"][index]
        if "text" in spec:
            return httpx.Response(spec.get("status", 200), text=spec["text"])
        return httpx.Response(spec.get("status", 200), json=spec["json"])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        deps = client.Deps(**{pack: client.Client(http, ENV | case.get("environment", {}))})
        impl = getattr(tasks, snake(operation) + "_impl")
        input = dict(case["input"])
        if case["id"].endswith("whole-float"):
            field = "scale" if pack == "figma" else "limit"
            input[field] = float(input[field])
        if "error" in expected_result:
            # Missing interaction guidance is intentionally Python-specific.
            match = (
                "no interaction source configured"
                if operation == "awaitButton"
                else re.escape(expected_result["error"])
            )
            with pytest.raises((ValueError, RuntimeError), match=match):
                await impl(ctx, input, deps=deps)
        else:
            result = await impl(ctx, input, deps=deps)
            assert json.loads(json.dumps(result, allow_nan=False)) == expected_result["output"]
    expected = case.get("pythonRequests", case["expected"]["requests"])
    assert len(calls) == len(expected)
    for actual, want in zip(calls, expected, strict=True):
        if pack == "linear":
            assert actual.method == "POST"
            assert str(actual.url) == "https://api.linear.app/graphql"
            assert actual.headers["authorization"] == ENV["LINEAR_API_KEY"]
            body = json.loads(actual.content)
            assert body["variables"] == want["variables"]
            continue
        assert actual.method == want["method"]
        if pack == "hubspot":
            assert str(actual.url) == "https://api.hubapi.com" + want["path"]
            assert actual.headers["authorization"] == "Bearer " + ENV["HUBSPOT_ACCESS_TOKEN"]
        else:
            assert str(actual.url) == want["url"]
            for key, value in want["headers"].items():
                assert normalize_multipart(actual.headers[key]) == normalize_multipart(value)
        if "multipart" in want:
            message = BytesParser(policy=policy.default).parsebytes(
                f"Content-Type: {actual.headers['content-type']}\r\n\r\n".encode() + actual.content
            )
            parts = {}
            for part in message.iter_parts():
                value = {"contentType": part.get_content_type(), "text": part.get_content()}
                if part.get_filename():
                    value["filename"] = part.get_filename()
                if isinstance(value["text"], bytes):
                    value["text"] = value["text"].decode("utf-8")
                parts[part.get_param("name", header="content-disposition")] = value
            assert parts == want["multipart"]
            continue
        if "body" in want:
            try:
                body = json.loads(actual.content)
            except ValueError:
                body = actual.content.decode()
            assert normalize_multipart(body) == normalize_multipart(want["body"])
        else:
            assert actual.content == b""
        if operation == "createWebhookMessage":
            assert "authorization" not in actual.headers
