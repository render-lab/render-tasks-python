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
    (Path(__file__).parents[1] / "scripts/fixtures/batch5-stripe.json").read_text()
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
            and "name" in wanted_body[0]
        ):
            wanted_body = sorted(wanted_body, key=lambda p: p["name"])
        actual_body = request_body(got)
        if wanted_body == "" and actual_body is None:
            actual_body = ""
        if got.headers.get("content-type", "").startswith(
            "application/x-www-form-urlencoded"
        ) and isinstance(wanted_body, str):
            assert sorted(parse_qsl(actual_body)) == sorted(parse_qsl(wanted_body))
        else:
            assert actual_body == wanted_body


@pytest.mark.parametrize("age,valid", [(0, True), (300, True), (301, False)])
async def test_webhook_rotation_and_age(age, valid):
    import hashlib
    import hmac

    from render_lab_tasks_stripe.client import Client

    payload = '{"id":"evt_1","type":"invoice.paid","data":{"object":{"id":"in_1"}}}'
    timestamp = 1788480000 - age
    signature = hmac.new(b"whsec_fixture", f"{timestamp}.{payload}".encode(), hashlib.sha256)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: pytest.fail("network"))
    ) as http:
        client = Client(http, {"STRIPE_WEBHOOK_SECRET": "whsec_fixture"})
        client.now = lambda: 1788480000.5
        request = {
            "payload": payload,
            "signature": f"t={timestamp},v1=old,v1={signature.hexdigest()}",
        }
        if valid:
            assert await client.verify_webhook(request) == {
                "id": "evt_1",
                "type": "invoice.paid",
                "verified": True,
                "data": {"id": "in_1"},
            }
        else:
            with pytest.raises(ValueError, match="Timestamp outside"):
                await client.verify_webhook(request)
        with pytest.raises(ValueError, match="No signatures found"):
            await client.verify_webhook({**request, "payload": payload + " "})
