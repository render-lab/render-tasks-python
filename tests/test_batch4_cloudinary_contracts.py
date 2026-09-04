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
    (Path(__file__).parents[1] / "scripts/fixtures/batch4-cloudinary.json").read_text()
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
        client.now = lambda: 1788480000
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
        if got.headers.get("content-type", "").startswith(
            "application/x-www-form-urlencoded"
        ) and isinstance(wanted_body, str):
            assert sorted(parse_qsl(actual_body)) == sorted(parse_qsl(wanted_body))
        else:
            assert actual_body == wanted_body


async def test_chunk_uploads_wait_for_final_result_and_preserve_range():
    from render_lab_tasks_cloudinary.client import Client

    calls = []

    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b"abcd"
            yield b"efgh"

    async def handle(request):
        if request.url.host == "source.example":
            assert "authorization" not in request.headers
            return httpx.Response(200, stream=Stream())
        calls.append(request)
        return httpx.Response(
            200, json={"public_id": "test", "asset_id": str(len(calls)), "done": len(calls) == 3}
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        result = await Client(http, ENV)._write(
            {
                "publicId": "test",
                "source": {"kind": "url", "url": "https://source.example/file"},
                "chunkSizeBytes": 3,
            },
            overwrite=True,
            large=True,
        )
    assert [r.headers["content-range"] for r in calls] == [
        "bytes 0-2/*",
        "bytes 3-5/*",
        "bytes 6-7/8",
    ]
    assert len({r.headers["x-unique-upload-id"] for r in calls}) == 1
    assert result["assetId"] == "3"
    assert (
        b"".join(
            base64.b64decode(next(p for p in request_body(r) if p["name"] == "file")["base64"])
            for r in calls
        )
        == b"abcdefgh"
    )


async def test_upload_stream_stops_at_source_byte_limit():
    from render_lab_tasks_cloudinary.client import Client

    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b"1234"
            yield b"5678"
            pytest.fail("source must stop at limit")

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=Stream()))
    ) as http:
        with pytest.raises(ValueError, match="source exceeds 5 bytes"):
            await Client(http, ENV)._write(
                {
                    "publicId": "test",
                    "source": {"kind": "url", "url": "https://source.example/file"},
                    "maxSourceBytes": 5,
                },
                overwrite=True,
            )
