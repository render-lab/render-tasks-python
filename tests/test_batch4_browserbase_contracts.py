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
    (Path(__file__).parents[1] / "scripts/fixtures/batch4-browserbase.json").read_text()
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
async def test_ts_contract(case, monkeypatch):
    pack = case["task"].split(".")[0]
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    tasks = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    responses = list(case.get("pythonResponses", case["responses"]))
    calls = []

    async def handle(request):
        assert responses, f"Unexpected request: {request.method} {request.url}"
        spec = responses.pop(0)
        calls.append(request)
        args = (
            {"content": base64.b64decode(spec["base64"])}
            if "base64" in spec
            else ({"json": spec["json"]} if "json" in spec else {"text": spec.get("text", "")})
        )
        response = httpx.Response(spec.get("status", 200), headers=spec.get("headers", {}), **args)
        for key in ("content-length", "content-type"):
            if key not in spec.get("headers", {}):
                response.headers.pop(key, None)
        return response

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = module.Client(http, {**ENV, **case.get("environment", {})})
        if pack in ("langsmith", "zendesk"):
            client.now = lambda: datetime(2026, 9, 4, tzinfo=UTC)
        if "browser" in case:
            from contextlib import asynccontextmanager

            class Page:
                url = case["browser"].get("url")

                def set_default_timeout(self, value):
                    pass

                async def goto(self, *args, **kwargs):
                    pass

                def locator(self, selector):
                    return self

                async def click(self):
                    pass

                async def fill(self, value):
                    pass

                async def inner_text(self):
                    return case["browser"]["text"]

                async def title(self):
                    return case["browser"].get("title")

                async def screenshot(self, **kwargs):
                    return base64.b64decode(case["browser"]["base64"])

            @asynccontextmanager
            async def page(session_id):
                await client.api.call("/sessions/" + session_id + "/debug")
                yield Page()

            monkeypatch.setattr(client, "page", page)
        deps = module.Deps(**{pack: client})
        raw = getattr(tasks, case["pythonExport"] + "_impl")
        expected = case.get("pythonExpected", case["expected"])
        args = [None] if case.get("noInput") else [None, case["input"]]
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


async def test_cdp_connection_closes_when_action_fails(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, Mock

    from render_lab_tasks_browserbase.client import Client

    page = SimpleNamespace(
        set_default_timeout=Mock(), goto=AsyncMock(side_effect=ValueError("navigation failed"))
    )
    browser = SimpleNamespace(contexts=[SimpleNamespace(pages=[page])], close=AsyncMock())
    connect = AsyncMock(return_value=browser)

    class Playwright:
        async def __aenter__(self):
            return SimpleNamespace(chromium=SimpleNamespace(connect_over_cdp=connect))

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr("playwright.async_api.async_playwright", Playwright)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={"wsUrl": "wss://fixture"})
        )
    ) as http:
        with pytest.raises(ValueError, match="navigation failed"):
            await Client(http, ENV).run_actions(
                {
                    "sessionId": "s1",
                    "actionTimeoutMs": 1234,
                    "actions": [{"type": "goto", "url": "https://example.org"}],
                }
            )
    page.set_default_timeout.assert_called_once_with(1234)
    browser.close.assert_awaited_once()


async def test_log_budget_applies_across_request_and_response():
    from render_lab_tasks_browserbase.client import Client

    raw = [
        {
            "method": "test",
            "pageId": 1,
            "request": {"rawBody": "abcd"},
            "response": {"rawBody": "x"},
        }
    ]
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=raw))
    ) as http:
        result = await Client(http, ENV).get_session_logs({"sessionId": "s1", "maxBytes": 4})
    assert (
        sum(
            log[part]["returnedBytes"] for log in result["logs"] for part in ("request", "response")
        )
        == 4
    )
    assert result["logs"][0]["response"]["text"] == ""
    assert result["page"]["truncated"] is True
