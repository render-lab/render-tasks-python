import asyncio
from types import SimpleNamespace

import httpx
import pytest
from render_lab_triggers import create_dispatch_server, render_dispatcher, run_cron
from render_lab_triggers.types import Adapter


class Dispatcher:
    def __init__(self, *, timeout=False, failure=False):
        self.calls = []
        self.timeout = timeout
        self.failure = failure

    async def start(self, task, args):
        self.calls.append((task, args))
        if self.failure:
            raise RuntimeError("vendor unavailable")
        return {"runId": "run-1"}

    async def run(self, task, args, timeout_ms):
        self.calls.append((task, args, timeout_ms))
        return {"runId": "run-1", "status": "succeeded", "results": [3], "timedOut": self.timeout}


@pytest.mark.parametrize(
    "body,args", [(b"", [{}]), (b'{"a":1}', [{"a": 1}]), (b"[1,2]", [1, 2]), (b"null", [None])]
)
async def test_dispatch_args_and_auth(body, args):
    dispatcher = Dispatcher()
    app = create_dispatch_server(workflow_slug="workflow", token="secret", dispatcher=dispatcher)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app), base_url="http://test"
    ) as client:
        assert (await client.get("/healthz")).text == "ok"
        assert (await client.post("/tasks/demo.run", content=body)).status_code == 401
        response = await client.post(
            "/tasks/demo.run", content=body, headers={"Authorization": "Bearer secret"}
        )
        assert response.status_code == 202
        assert response.json() == {"runId": "run-1"}
    assert dispatcher.calls == [("demo.run", args)]


@pytest.mark.parametrize("timed_out,status", [(False, 200), (True, 202)])
async def test_bounded_wait_response(timed_out, status):
    dispatcher = Dispatcher(timeout=timed_out)
    app = create_dispatch_server(
        workflow_slug="w", token="t", dispatcher=dispatcher, wait_timeout_ms=17
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/tasks/a?wait=true", json={}, headers={"Authorization": "Bearer t"}
        )
    assert response.status_code == status
    assert response.json() == (
        {"runId": "run-1", "status": "running"}
        if timed_out
        else {"runId": "run-1", "status": "succeeded", "results": [3]}
    )
    assert dispatcher.calls == [("a", [{}], 17)]


async def test_stream_body_limit_precedes_signature_and_ignores_content_length():
    verified = []
    adapter = Adapter(lambda request: verified.append(request) or True, lambda context: None)
    app = create_dispatch_server(workflow_slug="w", webhooks={"vendor": adapter}, max_body_bytes=4)
    chunks = iter([b"123", b"45", b"must not be read"])
    reads, sent = [], []

    async def receive():
        chunk = next(chunks)
        reads.append(chunk)
        return {"type": "http.request", "body": chunk, "more_body": True}

    async def send(message):
        sent.append(message)

    await app(
        {
            "type": "http",
            "method": "POST",
            "path": "/webhooks/vendor",
            "headers": [(b"content-length", b"1")],
        },
        receive,
        send,
    )
    assert sent[0]["status"] == 413
    assert reads == [b"123", b"45"]
    assert not verified


async def test_signature_before_json_then_mapping_and_errors():
    dispatcher = Dispatcher()
    adapter = Adapter(
        lambda request: request["headers"].get("x-signature") == "valid",
        lambda context: (
            {"task": "events.handle", "args": [context["body"]]} if context["body"] else None
        ),
    )
    app = create_dispatch_server(
        workflow_slug="w", token="t", dispatcher=dispatcher, webhooks={"vendor": adapter}
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app), base_url="http://test"
    ) as client:
        assert (await client.post("/webhooks/vendor", content="bad")).status_code == 401
        assert (
            await client.post("/webhooks/vendor", content="bad", headers={"X-Signature": "valid"})
        ).status_code == 400
        assert (
            await client.post("/webhooks/vendor", json={}, headers={"X-Signature": "valid"})
        ).status_code == 204
        assert (
            await client.post(
                "/webhooks/vendor", json={"event": 1}, headers={"X-Signature": "valid"}
            )
        ).status_code == 202
        dispatcher.failure = True
        assert (
            await client.post("/tasks/a", headers={"Authorization": "Bearer t"})
        ).status_code == 502
        for body in ["NaN", "1e999"]:
            assert (
                await client.post("/tasks/a", content=body, headers={"Authorization": "Bearer t"})
            ).status_code == 400
    assert dispatcher.calls[0] == ("events.handle", [{"event": 1}])


async def test_cron_env_and_explicit_empty_args(monkeypatch):
    monkeypatch.setenv("WORKFLOW_SLUG", "w")
    monkeypatch.setenv("CRON_TASK", "cron.run")
    monkeypatch.setenv("CRON_INPUT", '{"a":1}')
    dispatcher = Dispatcher()
    assert await run_cron(dispatcher=dispatcher) == {"runId": "run-1", "status": "running"}
    assert dispatcher.calls[-1] == ("cron.run", [{"a": 1}])
    result = await run_cron(dispatcher=dispatcher, args=[], wait=True, wait_timeout_ms=31)
    assert result["results"] == [3]
    assert dispatcher.calls[-1] == ("cron.run", [], 31)
    with pytest.raises(ValueError, match="WORKFLOW_SLUG"):
        await run_cron(workflow_slug="", dispatcher=dispatcher)


class Service:
    def __init__(self, mode):
        self.mode = mode
        self.closed = False
        self.calls = []
        self.entered = asyncio.Event()

    async def start_task(self, slug, args):
        self.calls.append((slug, args))
        return SimpleNamespace(id="run-1")

    async def task_run_events(self, ids):
        assert ids == ["run-1"]
        self.entered.set()
        try:
            if self.mode == "timeout":
                await asyncio.Event().wait()
            if self.mode == "network_timeout":
                raise TimeoutError("upstream timeout")
            if self.mode == "end":
                return
            yield SimpleNamespace(id="other", status="failed", results=[])
            yield SimpleNamespace(id="run-1", status="running", results=[])
            yield SimpleNamespace(id="run-1", status="succeeded", results=[{"ok": True}])
        finally:
            self.closed = True


@pytest.mark.parametrize("mode", ["success", "timeout", "end", "network_timeout", "cancel"])
async def test_sdk_dispatch_wait_cleanup(mode):
    service = Service(mode if mode != "cancel" else "timeout")
    dispatcher = render_dispatcher(slug="workflow", client=SimpleNamespace(workflows=service))
    if mode == "cancel":
        task = asyncio.create_task(dispatcher.run("demo.run", [3], 10000))
        await service.entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    elif mode in {"end", "network_timeout"}:
        with pytest.raises((RuntimeError, TimeoutError)):
            await dispatcher.run("demo.run", [3], 10000)
    else:
        result = await dispatcher.run("demo.run", [3], 1 if mode == "timeout" else 10000)
        assert result["timedOut"] is (mode == "timeout")
        if mode == "success":
            assert result["results"] == [{"ok": True}]
    assert service.calls == [("workflow/demo.run", [3])]
    assert service.closed


@pytest.mark.parametrize("status", ["completed", "succeeded"])
@pytest.mark.parametrize("items", [[], ["one"], ["one", "two"]])
async def test_raw_dispatch_preserves_list_result_envelope(status, items):
    class ListService(Service):
        async def task_run_events(self, ids):
            yield SimpleNamespace(id=ids[0], status=status, results=[items])

    service = ListService("success")
    dispatcher = render_dispatcher(slug="workflow", client=SimpleNamespace(workflows=service))
    result = await dispatcher.run("items.list", [], 10000)
    assert result["results"] == [items]
