import json
from unittest.mock import AsyncMock

import httpx
import pytest
from render_lab_tasks_slack.client import SlackDeps, SlackWebAPI, SlackWebhook
from render_lab_tasks_slack.render import render_blocks
from render_lab_tasks_slack.tasks import post_message_impl


async def test_default_console_fallback_without_secrets(ctx, capsys):
    assert await post_message_impl(ctx, {"text": "Hello"}) == {"delivered": False}
    assert capsys.readouterr().out == "[slack] Hello\n"


async def test_console_channel_and_token_without_channel(ctx, capsys, monkeypatch):
    monkeypatch.setenv("SLACK_BOT_TOKEN", "fixture-token")
    assert await post_message_impl(ctx, {"text": "Hello"}) == {"delivered": False}
    assert "Hello" in capsys.readouterr().out
    monkeypatch.delenv("SLACK_BOT_TOKEN")
    assert await post_message_impl(ctx, {"text": "Hello", "channel": "C1"}) == {
        "delivered": False,
        "channel": "C1",
    }
    assert "[slack C1] Hello" in capsys.readouterr().out


async def test_webhook_payload_and_lazy_url(ctx):
    requests = []
    env = {}

    def handler(request):
        requests.append(request)
        assert json.loads(request.content) == {
            "text": "Hello",
            "blocks": [],
            "attachments": [{"color": "good"}],
            "username": "Robot",
        }
        return httpx.Response(200, text="ok")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        webhook = SlackWebhook(http, env)
        env["SLACK_WEBHOOK_URL"] = "https://hooks.slack.com/services/test-only"
        result = await post_message_impl(
            ctx,
            {
                "text": "Hello",
                "blocks": [],
                "attachments": [{"color": "good"}],
                "username": "Robot",
                "channel": "C1",
            },
            deps=SlackDeps(webhook),
        )
    assert result == {"delivered": True, "channel": "C1"}
    assert len(requests) == 1


async def test_bot_route_wins_and_maps_timestamp(ctx):
    webhook = AsyncMock()

    def handler(request):
        assert request.url == "https://slack.com/api/chat.postMessage"
        assert request.headers["authorization"] == "Bearer test-bot"
        assert json.loads(request.content) == {"text": "Hello", "channel": "C1", "blocks": []}
        return httpx.Response(200, json={"ok": True, "channel": "C1", "ts": "123.456"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        env = {}
        web = SlackWebAPI(http, env)
        env["SLACK_BOT_TOKEN"] = "test-bot"
        result = await post_message_impl(
            ctx,
            {"text": "Hello", "channel": "C1", "blocks": [], "username": "ignored"},
            deps=SlackDeps(webhook, web),
        )
    webhook.post.assert_not_awaited()
    assert result == {"delivered": True, "channel": "C1", "ts": "123.456"}
    assert json.loads(json.dumps(result)) == result


def test_generated_blocks():
    assert render_blocks(
        {
            "text": "fallback",
            "title": "Digest",
            "context": ["Repo: o/r", "Live"],
            "markdown": "**Two** issues",
        }
    ) == [
        {"type": "header", "text": {"type": "plain_text", "text": "Digest"}},
        {"type": "context", "elements": [{"type": "mrkdwn", "text": "*Repo:* o/r  |  Live"}]},
        {"type": "divider"},
        {"type": "section", "text": {"type": "mrkdwn", "text": "*Two* issues"}},
    ]


def test_explicit_empty_blocks_override_generated_blocks():
    assert render_blocks({"text": "fallback", "title": "ignored", "blocks": []}) == []
    assert render_blocks({"text": "fallback"}) is None


@pytest.mark.parametrize("status", [429, 500])
async def test_webhook_status_failure_no_retry_or_url_exposure(ctx, status):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(status, text="failure")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(RuntimeError, match=f"Slack webhook HTTP {status}") as error:
            await post_message_impl(
                ctx,
                {"text": "Hello"},
                deps=SlackDeps(
                    SlackWebhook(
                        http,
                        {"SLACK_WEBHOOK_URL": "https://hooks.slack.com/services/secret-fixture"},
                    )
                ),
            )
    assert "secret-fixture" not in str(error.value)
    assert len(requests) == 1


async def test_webhook_transport_failure_omits_url(ctx):
    def handler(request):
        raise httpx.ConnectError(str(request.url), request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(RuntimeError, match="transport failed") as error:
            await post_message_impl(
                ctx,
                {"text": "Hello"},
                deps=SlackDeps(
                    SlackWebhook(
                        http,
                        {"SLACK_WEBHOOK_URL": "https://hooks.slack.com/services/secret-fixture"},
                    )
                ),
            )
    assert error.value.__suppress_context__
    assert "secret-fixture" not in str(error.value)


async def test_api_error_is_not_a_success(ctx):
    webhook = AsyncMock()
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"ok": False, "error": "channel_not_found"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(RuntimeError, match="channel_not_found"):
            await post_message_impl(
                ctx,
                {"text": "Hello", "channel": "C1"},
                deps=SlackDeps(webhook, SlackWebAPI(http, {"SLACK_BOT_TOKEN": "test-bot"})),
            )
    webhook.post.assert_not_awaited()
    assert len(requests) == 1


async def test_web_api_missing_token_fails_lazily():
    async with httpx.AsyncClient() as http:
        web = SlackWebAPI(http, {})
        with pytest.raises(ValueError, match="SLACK_BOT_TOKEN"):
            await web.post_message({"text": "Hello", "channel": "C1"})


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (
            {"unfurlLinks": False, "unfurlMedia": False},
            {"unfurl_links": False, "unfurl_media": False},
        ),
        ({"unfurlLinks": True}, {"unfurl_links": True}),
        ({}, {}),
    ],
)
async def test_webhook_sends_unfurl_flags_only_when_set(ctx, flags, expected):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, text="ok")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        webhook = SlackWebhook(http, {"SLACK_WEBHOOK_URL": "https://hooks.slack.com/services/x"})
        await post_message_impl(ctx, {"text": "Hello", **flags}, deps=SlackDeps(webhook))
    assert bodies == [{"text": "Hello", **expected}]


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (
            {"unfurlLinks": False, "unfurlMedia": False},
            {"unfurl_links": False, "unfurl_media": False},
        ),
        ({"unfurlMedia": True}, {"unfurl_media": True}),
        ({}, {}),
    ],
)
async def test_bot_route_sends_unfurl_flags_only_when_set(ctx, flags, expected):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"ok": True, "channel": "C1", "ts": "123.456"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        web = SlackWebAPI(http, {"SLACK_BOT_TOKEN": "test-bot"})
        await post_message_impl(
            ctx, {"text": "Hello", "channel": "C1", **flags}, deps=SlackDeps(AsyncMock(), web)
        )
    assert bodies == [{"text": "Hello", "channel": "C1", **expected}]
