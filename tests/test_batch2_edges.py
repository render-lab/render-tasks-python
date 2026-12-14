"""Retry, cancellation, injection, and boundary cases not exercised by happy-path DTOs."""

import importlib
import inspect
import json

import httpx
import pytest
from render import Workflows

from tests.test_batch2_contracts import FIXTURES


@pytest.mark.parametrize("pack", sorted({c["task"].split(".")[0] for c in FIXTURES}))
def test_task_names_signatures_and_source_retry_policies(pack):
    module = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    cases = {c["task"]: c for c in FIXTURES if c["task"].startswith(pack + ".")}
    assert set(module.app._registry.get_task_names()) == set(cases)
    for name, case in cases.items():
        definition = module.app._registry.get_task(name)
        assert list(inspect.signature(definition.func).parameters) == (
            ["ctx"] if case.get("noInput") else ["ctx", "input"]
        )
        retry = case["expected"]["retry"]
        assert definition.options.retry.max_retries == retry["maxRetries"]
        assert definition.options.retry.wait_duration_ms == retry["waitDurationMs"]
        assert definition.options.retry.backoff_scaling == retry.get("backoffScaling", 1)
        raw = getattr(module, case["pythonExport"] + "_impl")
        assert inspect.signature(raw).parameters["deps"].kind == inspect.Parameter.KEYWORD_ONLY


def test_all_batch_apps_compose_without_collisions():
    packs = {c["task"].split(".")[0] for c in FIXTURES}
    apps = [importlib.import_module(f"render_lab_tasks_{p}.tasks").app for p in packs]
    app = Workflows.from_workflows(*apps)
    assert len(app._registry.get_task_names()) == 99


async def test_resend_inbox_checked_once_and_reply_is_json():
    from render_lab_tasks_resend.client import Client, Deps
    from render_lab_tasks_resend.tasks import await_reply_impl

    class Inbox:
        calls = 0

        async def find_reply(self, input):
            self.calls += 1
            return (
                None
                if self.calls == 1
                else {"from": "a@example.test", "text": "Yes", "receivedAt": "now"}
            )

    async with httpx.AsyncClient() as http:
        inbox = Inbox()
        deps = Deps(resend=Client(http, {}), inbox=inbox)
        with pytest.raises(RuntimeError, match="no reply yet"):
            await await_reply_impl(
                None, {"toAddress": "a@example.test", "correlationId": "id"}, deps=deps
            )
        assert inbox.calls == 1
        result = await await_reply_impl(
            None, {"toAddress": "a@example.test", "correlationId": "id"}, deps=deps
        )
        assert result == {
            "replied": True,
            "from": "a@example.test",
            "text": "Yes",
            "receivedAt": "now",
        }
        assert inbox.calls == 2


@pytest.mark.parametrize("field", ["to", "subject"])
async def test_gmail_rejects_header_injection_before_http(field):
    from render_lab_tasks_gmail.client import Client

    async with httpx.AsyncClient() as http:
        input = {"to": "a@example.test", "subject": "Hello", "body": "Body"}
        input[field] += "\r\nBcc: other@example.test"
        with pytest.raises(ValueError, match="CR or LF"):
            await Client(http, {}).send(input)


async def test_utf16_body_cap_does_not_return_lone_surrogate():
    import base64

    from render_lab_tasks_gmail.client import Client

    rows = [
        {"messages": [{"id": "m"}]},
        {"id": "m", "payload": {"body": {"data": base64.b64encode("a🐍b".encode()).decode()}}},
    ]
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda req: httpx.Response(200, json=rows.pop(0)))
    ) as http:
        result = await Client(http, {"GOOGLE_ACCESS_TOKEN": "test"}).get_full_thread(
            {"id": "t", "maxBodyChars": 2}
        )
        assert result["messages"][0]["body"] == "a"
        assert result["truncated"] is True
        json.dumps(result, ensure_ascii=False).encode()


@pytest.mark.parametrize("limit", [-1, 1.5, True, float("nan")])
async def test_gmail_rejects_invalid_limits_locally(limit):
    from render_lab_tasks_gmail.client import Client

    async with httpx.AsyncClient() as http:
        with pytest.raises(ValueError, match="nonnegative integer"):
            await Client(http, {}).get_full_thread({"id": "t", "maxMessages": limit})


async def test_http_explicit_null_body_and_json_boolean_matching():
    from render_lab_tasks_http.client import Client

    calls = []

    def handle(req):
        calls.append(req)
        return httpx.Response(200, json={"done": 1})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = Client(http)
        await client.request({"url": "https://example.test", "method": "POST", "body": None})
        assert calls[0].content == b"null"
        with pytest.raises(RuntimeError, match="condition not met"):
            await client.poll(
                {
                    "url": "https://example.test",
                    "until": {"jsonEquals": {"path": "done", "value": True}},
                }
            )
        assert len(calls) == 2


@pytest.mark.parametrize(
    "pack,operation,input",
    [
        ("gdrive", "upload", {"name": "a", "content": "x", "mimeType": "text/plain\r\nx: y"}),
        (
            "strapi",
            "upload",
            {"filename": "a", "contentType": "text/plain", "base64": "eHh4" * 700000},
        ),
        (
            "sanity",
            "upload_asset",
            {"assetType": "file", "contentType": "text/plain", "base64": "eHh4" * 700000},
        ),
        (
            "salesforce",
            "submit_bulk_ingest",
            {"object": "Contact", "operation": "insert", "csv": "x" * 4000001},
        ),
    ],
)
async def test_invalid_upload_fails_before_credentials_or_http(pack, operation, input):
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    async with httpx.AsyncClient() as http:
        with pytest.raises(ValueError):
            await getattr(module.Client(http, {}), operation)(input)


async def test_failed_bulk_upload_keeps_created_job_id_and_does_not_retry():
    from render_lab_tasks_salesforce.client import Client

    responses = [httpx.Response(200, json={"id": "job-created"}), httpx.Response(503, text="busy")]
    calls = []

    def handle(req):
        calls.append(req)
        return responses.pop(0)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = Client(
            http,
            {
                "SALESFORCE_INSTANCE_URL": "https://sales.example.test",
                "SALESFORCE_ACCESS_TOKEN": "test",
            },
        )
        with pytest.raises(RuntimeError, match="job-created.*Inspect or abort"):
            await client.submit_bulk_ingest(
                {"object": "Contact", "operation": "insert", "csv": "LastName\nAlice\n"}
            )
        assert len(calls) == 2


@pytest.mark.parametrize(
    "pack,operation,input",
    [
        ("gcal", "list_events", {}),
        ("gdrive", "get_file", {"fileId": "f"}),
        ("gmail", "get_message", {"id": "m"}),
        ("contentful", "get_entry", {"id": "e"}),
        ("resend", "list_audiences", {}),
        ("salesforce", "get_record", {"object": "Contact", "recordId": "r"}),
        ("sanity", "get_document", {"id": "d"}),
        ("strapi", "find", {"pluralApiId": "articles"}),
    ],
)
async def test_credentials_are_lazy_and_required_at_use(pack, operation, input):
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    async with httpx.AsyncClient() as http:
        client = module.Client(http, {})
        with pytest.raises(ValueError, match="required"):
            await getattr(client, operation)(input)


@pytest.mark.parametrize(
    "left,right,expected",
    [
        (1.0, 1, True),
        (-0.0, 0, True),
        (True, 1, False),
        ({"b": 1, "a": 2}, {"a": 2, "b": 1}, False),
        ({"2": 1, "1": 2}, {"1": 2, "2": 1}, True),
        ([1.0, {"n": -0.0}], [1, {"n": 0}], True),
    ],
)
def test_json_predicate_matches_javascript_number_and_key_order(left, right, expected):
    from render_lab_tasks_http.client import json_equal

    assert json_equal(left, right) is expected


@pytest.mark.parametrize(
    "op,input",
    [
        ("request", {"url": "https://example.test"}),
        ("poll", {"url": "https://example.test", "until": {"status": 200}}),
        ("graphql", {"url": "https://example.test", "query": "{ n }"}),
        ("paginate", {"url": "https://example.test"}),
    ],
)
async def test_invalid_json_number_does_not_escape_http_task(op, input):
    from render_lab_tasks_http.client import Client

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200, text='{"n":NaN}', headers={"content-type": "application/json"}
            )
        )
    ) as http:
        result = await getattr(Client(http), op)(input)
        json.dumps(result, allow_nan=False)
        assert "json" not in result
        if op == "graphql":
            assert result == {}
        if op == "paginate":
            assert result["pages"] == []


@pytest.mark.parametrize(
    "url,want",
    [
        ("https://EXAMPLE.com:443/", "example.com"),
        ("http://user:pass@EXAMPLE.com:80/", "example.com"),
        ("https://example.com:8443/", "example.com:8443"),
        ("https://[::1]:443/", "[::1]"),
    ],
)
def test_scrape_host_normalization(url, want):
    from render_lab_tasks_scrape.html import host

    assert host(url) == want


@pytest.mark.parametrize("size", [0, 4, 1_048_576, 1_048_577])
async def test_http_download_preserves_binary_bytes_and_enforces_limit(size):
    import base64

    from render_lab_tasks_http.client import Client

    data = bytes([0, 1, 128, 255]) * (size // 4) + bytes(size % 4)
    transport = httpx.MockTransport(lambda _: httpx.Response(200, content=data))
    async with httpx.AsyncClient(transport=transport) as http:
        download = Client(http).download
        if size > 1_048_576:
            with pytest.raises(ValueError):
                await download({"url": "https://x/binary"})
        else:
            result = await download({"url": "https://x/binary"})
            assert result["bytes"] == size
            assert base64.b64decode(result["base64"]) == data
