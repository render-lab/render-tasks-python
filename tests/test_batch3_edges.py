"""Credential, replay, streaming, registry, and boundary checks for batch three."""

import importlib
import inspect
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from render import Workflows

from tests.test_batch3_contracts import ENV, FIXTURES

PACKS = sorted({c["task"].split(".")[0] for c in FIXTURES})


@pytest.mark.parametrize("pack", PACKS)
def test_registration_and_retry_matches_typescript(pack):
    module = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    cases = {c["task"]: c for c in FIXTURES if c["task"].startswith(pack + ".")}
    assert set(module.app._registry.get_task_names()) == set(cases)
    for name, case in cases.items():
        task = module.app._registry.get_task(name)
        assert list(inspect.signature(task.func).parameters) == ["ctx", "input"]
        retry = case["expected"]["retry"]
        assert task.options.retry.max_retries == retry["maxRetries"]
        assert task.options.retry.wait_duration_ms == retry["waitDurationMs"]
        assert task.options.retry.backoff_scaling == retry.get("backoffScaling", 1)
        raw = getattr(module, case["pythonExport"] + "_impl")
        assert inspect.signature(raw).parameters["deps"].kind is inspect.Parameter.KEYWORD_ONLY


def test_batch_apps_compose():
    apps = [importlib.import_module(f"render_lab_tasks_{p}.tasks").app for p in PACKS]
    assert len(Workflows.from_workflows(*apps)._registry.get_task_names()) == 119


@pytest.mark.parametrize("pack", PACKS)
def test_root_import_never_reads_credentials_or_registers(pack):
    code = f"""
import os, sys
class Forbidden:
    def __getattr__(self,key): raise AssertionError('environment accessed')
    def __getitem__(self,key): raise AssertionError('environment accessed')
os.environ = Forbidden()
import render_lab_tasks_{pack}
assert 'render' not in sys.modules
assert 'httpx' not in sys.modules
"""
    subprocess.run([sys.executable, "-I", "-c", code], check=True)


@pytest.mark.parametrize("pack", PACKS)
async def test_missing_credentials_are_lazy_and_no_http_retry(pack):
    case = next(
        c
        for c in FIXTURES
        if c["task"].startswith(pack + ".")
        and c.get("pythonResponses", c["responses"])
        and "error" not in c["expected"]
    )
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(503, text="unavailable")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = module.Client(http, {})
        with pytest.raises(ValueError, match="required"):
            await getattr(client, case["pythonExport"])(case["input"])
        assert calls == []
        with pytest.raises(RuntimeError):
            await getattr(module.Client(http, ENV), case["pythonExport"])(case["input"])
        assert len(calls) == 1


@pytest.mark.parametrize(
    "cursor",
    [
        "https://attacker.example/job",
        "http://api.firecrawl.dev/v2/crawl/a",
        "https://api.firecrawl.dev.attacker.example/job",
        "https://user:pass@api.firecrawl.dev/v2/crawl/a",
        "https://api.firecrawl.dev:8443/v2/crawl/a",
    ],
)
async def test_firecrawl_cursor_cannot_leak_key(cursor):
    from render_lab_tasks_firecrawl.client import Client

    async with httpx.AsyncClient() as http:
        with pytest.raises(ValueError, match="cursor must use"):
            await Client(http, {}).get_job_results(
                {
                    "kind": "crawl",
                    "jobId": "j",
                    "cursor": cursor,
                    "maxResults": 1,
                    "maxContentChars": 100,
                }
            )


async def test_export_redirect_does_not_download_body_or_forward_credentials():
    from render_lab_tasks_posthog.client import Client

    calls = []

    class Unreadable(httpx.AsyncByteStream):
        async def __aiter__(self):
            raise AssertionError("export bytes must never be read")
            yield b""

    def handle(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(200, json={"has_content": True})
        assert len(calls) == 2
        return httpx.Response(
            302, headers={"location": "https://storage.example/file.csv"}, stream=Unreadable()
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        result = await Client(http, ENV).await_export({"exportId": "e"})
    assert result["downloadUrl"] == "https://storage.example/file.csv"
    assert len(calls) == 2
    assert all(r.url.host == "us.posthog.com" for r in calls)


async def test_zendesk_basic_fallback_and_oauth_precedence():
    from render_lab_tasks_zendesk.client import Client

    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(200, json={"ticket": {"id": 1, "status": "open"}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        env = {
            "ZENDESK_SUBDOMAIN": "test",
            "ZENDESK_EMAIL": "a@example.com",
            "ZENDESK_API_TOKEN": "secret",
        }
        await Client(http, env).get_ticket({"ticketId": 1})
        await Client(http, {**env, "ZENDESK_OAUTH_TOKEN": "oauth"}).get_ticket({"ticketId": 1})
    import base64

    assert (
        calls[0].headers["authorization"]
        == "Basic " + base64.b64encode(b"a@example.com/token:secret").decode()
    )
    assert calls[1].headers["authorization"] == "Bearer oauth"


async def test_webhook_signature_can_be_verified_without_rest_credentials():
    from render_lab_tasks_zendesk.client import Client

    fixture = next(c for c in FIXTURES if c["id"] == "zendesk.verifyWebhook")
    async with httpx.AsyncClient() as http:
        client = Client(http, {"ZENDESK_WEBHOOK_SECRET": "fixture-secret"})
        client.now = lambda: datetime(2026, 9, 4, tzinfo=UTC)
        assert await client.verify_webhook(fixture["input"]) == {"valid": True}
        client.now = lambda: datetime(2026, 9, 4, tzinfo=UTC) + timedelta(seconds=301)
        assert await client.verify_webhook(fixture["input"]) == {"valid": False}


async def test_exa_duplicate_create_reads_back_external_id():
    from render_lab_tasks_exa.client import Client

    rows = [
        httpx.Response(409, text="duplicate"),
        httpx.Response(
            200,
            json={
                "id": "ws",
                "externalId": "stable",
                "status": "idle",
                "createdAt": "now",
                "updatedAt": "now",
            },
        ),
    ]
    calls = []

    def handle(request):
        calls.append(request)
        return rows.pop(0)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        result = await Client(http, ENV).create_webset(
            {"externalId": "stable", "query": "test", "count": 1}
        )
    assert result["id"] == "ws"
    assert calls[1].method == "GET"
    assert calls[1].url.path.endswith("/stable")


async def test_langsmith_upsert_queries_exact_ids_and_preserves_workspace_header():
    from render_lab_tasks_langsmith.client import Client

    calls = []

    def handle(request):
        calls.append(request)
        if request.method == "GET":
            assert request.url.params.get_list("id") == ["old"]
            return httpx.Response(200, json=[{"id": "old"}])
        assert request.method == "PATCH"
        return httpx.Response(200, json={})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        result = await Client(http, {**ENV, "LANGSMITH_WORKSPACE_ID": "workspace"}).upsert_examples(
            {"datasetId": "ds", "examples": [{"id": "old", "inputs": {}}]}
        )
    assert result == {"exampleIds": ["old"]}
    assert len(calls) == 2
    assert all(r.headers["x-tenant-id"] == "workspace" for r in calls)


async def test_langsmith_default_page_is_bounded_and_continuable():
    from render_lab_tasks_langsmith.client import Client

    calls = []

    def handle(request):
        calls.append(request)
        offset = int(request.url.params["offset"])
        return httpx.Response(
            200,
            json=[
                {"id": str(i), "dataset_id": "ds", "inputs": {}, "created_at": "now"}
                for i in range(offset, offset + 100)
            ],
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        result = await Client(http, ENV).list_examples({"datasetId": "ds"})
    assert len(calls) == 10
    assert len(result["examples"]) == 1000
    assert result["nextOffset"] == 1000
    json.dumps(result, allow_nan=False)
