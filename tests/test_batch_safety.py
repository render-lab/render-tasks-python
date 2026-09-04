import importlib
import inspect
import subprocess
import sys
from unittest.mock import AsyncMock

import httpx
import pytest

from tests.batch_contracts import ENV, FIXTURES, snake

PACKS = sorted({case["task"].split(".")[0] for case in FIXTURES})
READS = {
    "cloudflare": ("listDnsRecords", {}),
    "discord": ("listMessages", {"channelId": "c"}),
    "figma": ("getFile", {"fileKey": "f"}),
    "gitlab": ("listMergeRequests", {"project": "g/p"}),
    "hubspot": ("getContact", {"contactId": "c"}),
    "intercom": ("getContact", {"contactId": "c"}),
    "jira": ("getIssue", {"issueKey": "A-1"}),
    "linear": ("getIssue", {"id": "i"}),
    "pagerduty": ("getIncident", {"incidentId": "i"}),
    "sentry": ("getIssue", {"issueId": "i"}),
}


@pytest.mark.parametrize("pack", PACKS)
async def test_client_construction_is_lazy_and_missing_credentials_fail_before_http(pack, ctx):
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: calls.append(r))) as http:
        client = module.Client(http, {})
        assert calls == []
        name, input = READS[pack]
        with pytest.raises(ValueError, match="required"):
            await getattr(client, snake(name))(input)
    assert calls == []


@pytest.mark.parametrize("pack", PACKS)
@pytest.mark.parametrize("status", [429, 503])
async def test_vendor_failure_is_one_attempt(pack, status):
    module = importlib.import_module(f"render_lab_tasks_{pack}.client")
    calls = []

    async def handle(request):
        calls.append(request)
        return httpx.Response(status, text="try later")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        client = module.Client(http, ENV)
        name, input = READS[pack]
        with pytest.raises(RuntimeError, match=str(status)):
            await getattr(client, snake(name))(input)
    assert len(calls) == 1


@pytest.mark.parametrize("pack", PACKS + ["core"])
def test_new_package_root_is_inert_without_environment(pack):
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            f"""
import os, sys
class ForbiddenEnvironment:
    def __getattr__(self, name): raise AssertionError("environment accessed")
    def __getitem__(self, name): raise AssertionError("environment accessed")
os.environ = ForbiddenEnvironment()
import render_lab_tasks_{pack}
assert 'render' not in sys.modules
assert 'httpx' not in sys.modules
""",
        ],
        check=True,
    )


@pytest.mark.parametrize("pack", PACKS)
def test_complete_registration_and_retry_policy(pack):
    module = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    names = {case["task"] for case in FIXTURES if case["task"].startswith(pack + ".")}
    assert set(module.app._registry.get_task_names()) == names
    for name in names:
        task = module.app._registry.get_task(name)
        assert list(inspect.signature(task.func).parameters) == ["ctx", "input"]
        retry = task.options.retry
        waiting = name in ("discord.awaitButton", "discord.awaitReaction")
        assert retry.max_retries == (360 if waiting else 4 if pack == "pagerduty" else 3)
        assert retry.wait_duration_ms == (10000 if waiting else 1000)
        assert retry.backoff_scaling == (1 if waiting else 2)


async def test_button_store_wait_then_click_without_bot_credentials(ctx):
    from render_lab_tasks_discord.client import Deps
    from render_lab_tasks_discord.tasks import await_button_impl

    store = AsyncMock()
    store.find_click.side_effect = [None, {"userId": "u", "customId": "approve"}]
    bot = AsyncMock()
    deps = Deps(discord=bot, interactions=store)
    with pytest.raises(RuntimeError, match="no click yet"):
        await await_button_impl(ctx, {"messageId": "m", "customId": "approve"}, deps=deps)
    result = await await_button_impl(ctx, {"messageId": "m", "customId": "approve"}, deps=deps)
    assert result == {"clicked": True, "userId": "u", "customId": "approve"}
    assert bot.mock_calls == []
    assert store.find_click.call_args.args == ("m", "approve")


@pytest.mark.parametrize("filename", ["bad\rname.txt", "bad\nname.txt", 'bad"name.txt'])
async def test_jira_attachment_rejects_header_injection_before_network(filename, ctx):
    from render_lab_tasks_jira.client import Client, Deps
    from render_lab_tasks_jira.tasks import add_attachment_impl

    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: calls.append(r))) as http:
        with pytest.raises(ValueError, match="filename"):
            await add_attachment_impl(
                ctx,
                {"issueKey": "A-1", "filename": filename, "content": "hi"},
                deps=Deps(jira=Client(http, {})),
            )
    assert calls == []


async def test_linear_partial_graphql_error_is_not_reported_as_success(ctx):
    from render_lab_tasks_linear.client import Client, Deps
    from render_lab_tasks_linear.tasks import get_issue_impl

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(
                200, json={"data": {"issue": {"id": "i"}}, "errors": [{"message": "forbidden"}]}
            )
        )
    ) as http:
        with pytest.raises(RuntimeError, match="forbidden"):
            await get_issue_impl(ctx, {"id": "i"}, deps=Deps(linear=Client(http, ENV)))
