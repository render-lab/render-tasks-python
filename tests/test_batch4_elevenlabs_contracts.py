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
    (Path(__file__).parents[1] / "scripts/fixtures/batch4-elevenlabs.json").read_text()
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
        assert request_body(got) == wanted_body


async def test_audio_stream_stops_when_inline_limit_exceeded():
    from render_lab_tasks_elevenlabs.client import Client

    closed = []

    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b"1234"
            yield b"5678"
            pytest.fail("audio must not be read after overflow")

        async def aclose(self):
            closed.append(True)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=Stream()))
    ) as http:
        with pytest.raises(ValueError, match="5-byte inline limit"):
            await Client(http, ENV).create_speech(
                {"voiceId": "voice", "text": "hello", "maxInlineBytes": 5}
            )
    assert closed == [True]


async def test_signed_put_never_receives_vendor_key_or_exposes_url():
    from render_lab_tasks_elevenlabs.client import Client

    async def handle(request):
        if request.method == "PUT":
            assert "xi-api-key" not in request.headers
            raise httpx.ConnectError(
                "failed https://storage.example?secret=private", request=request
            )
        return httpx.Response(200, content=b"audio")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        with pytest.raises(ValueError) as error:
            await Client(http, ENV).create_speech(
                {
                    "voiceId": "voice",
                    "text": "hello",
                    "destination": {
                        "kind": "signedPut",
                        "url": "https://storage.example?secret=private",
                        "reference": "audio",
                        "maxBytes": 100,
                    },
                }
            )
    assert "private" not in str(error.value)


async def test_invalid_destination_fails_before_generating_audio():
    from render_lab_tasks_elevenlabs.client import Client

    async def handle(request):
        pytest.fail("must validate destination before charged generation")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        with pytest.raises(ValueError, match="HTTPS"):
            await Client(http, ENV).create_speech(
                {
                    "voiceId": "voice",
                    "text": "hello",
                    "destination": {
                        "kind": "signedPut",
                        "url": "http://storage.example",
                        "reference": "audio",
                        "maxBytes": 100,
                    },
                }
            )
