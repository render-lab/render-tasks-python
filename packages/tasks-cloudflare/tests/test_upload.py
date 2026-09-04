import json
from email import policy
from email.parser import BytesParser

import httpx
import pytest
from render_lab_tasks_cloudflare.client import Client
from render_lab_tasks_core.http import ApiError

ENV = {"CLOUDFLARE_API_TOKEN": "test-token", "CLOUDFLARE_ACCOUNT_ID": "test-account"}


async def test_upload_preserves_unicode_script_as_module_and_metadata():
    calls = []
    script = 'export default {fetch() {return new Response("héllo 🌍");}};\r\n'

    async def handle(request):
        calls.append(request)
        return httpx.Response(200, json={"success": True, "result": {"id": "test-worker"}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        assert await Client(http, ENV).deploy_worker(
            {"scriptName": "test-worker", "script": script}
        ) == {"scriptName": "test-worker", "deployed": True}
    assert len(calls) == 1
    request = calls[0]
    assert request.method == "PUT"
    assert str(request.url).endswith("/accounts/test-account/workers/scripts/test-worker")
    assert request.headers["authorization"] == "Bearer test-token"
    message = BytesParser(policy=policy.default).parsebytes(
        f"Content-Type: {request.headers['content-type']}\r\n\r\n".encode() + request.content
    )
    parts = list(message.iter_parts())
    assert len(parts) == 2
    assert parts[0].get_param("name", header="content-disposition") == "metadata"
    assert json.loads(parts[0].get_payload(decode=True)) == {"main_module": "worker.js"}
    assert parts[1].get_param("name", header="content-disposition") == "worker.js"
    assert parts[1].get_content_type() == "application/javascript+module"
    assert parts[1].get_payload(decode=True).decode() == script


@pytest.mark.parametrize("status", [400, 429, 503])
async def test_upload_failure_is_one_attempt(status):
    calls = []

    async def handle(request):
        calls.append(request)
        return httpx.Response(status, json={"success": False, "errors": []})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        with pytest.raises(ApiError) as error:
            await Client(http, ENV).deploy_worker({"scriptName": "test-worker", "script": "bad"})
    assert error.value.status == status
    assert len(calls) == 1
