import pytest

from examples.incident_response.main import app, route_errors


class Harness:
    def __init__(self, rows):
        self.rows, self.calls = rows, []

    async def run(self, task, input):
        self.calls.append((task.name, input))
        if task.name == "sentry.listNewErrors":
            return self.rows
        if task.name == "jira.createIssue":
            return {"key": "OPS-1", "id": "1", "url": "https://example.test/OPS-1"}
        if task.name == "pagerduty.trigger":
            return {"dedupKey": input["dedupKey"], "status": "success"}
        if task.name == "discord.postMessage":
            return {"messageId": "m", "channelId": input["channelId"]}
        raise AssertionError(task.name)


ERROR = {"id": "e", "title": "Failure", "permalink": "https://sentry.test/e"}


@pytest.mark.parametrize("rows", [[], [ERROR], ERROR])
async def test_dry_run_reads_without_writes_and_handles_sdk_singleton(rows):
    ctx = Harness(rows)
    result = await route_errors.func(ctx, {"sentryProject": "app"})
    assert result["issuesProcessed"] == (0 if rows == [] else 1)
    assert result["dryRun"] is True
    assert [name for name, _ in ctx.calls] == ["sentry.listNewErrors"]


async def test_composition_uses_durable_children_and_links_outputs():
    ctx = Harness([ERROR])
    result = await route_errors.func(
        ctx,
        {"sentryProject": "app", "jiraProjectKey": "OPS", "discordChannelId": "c", "dryRun": False},
    )
    assert result == {
        "dryRun": False,
        "issuesProcessed": 1,
        "incidents": [{"sentryIssueId": "e", "jiraKey": "OPS-1", "pagerDutyDedupKey": "sentry:e"}],
    }
    assert [name for name, _ in ctx.calls] == [
        "sentry.listNewErrors",
        "jira.createIssue",
        "pagerduty.trigger",
        "discord.postMessage",
    ]
    assert ctx.calls[2][1]["details"]["jira"] == "https://example.test/OPS-1"
    assert "OPS-1" in ctx.calls[3][1]["content"]


async def test_zero_limit_is_a_noop():
    ctx = Harness([ERROR])
    assert (await route_errors.func(ctx, {"sentryProject": "app", "limit": 0}))[
        "issuesProcessed"
    ] == 0
    assert ctx.calls == []


async def test_invalid_live_config_fails_before_reads():
    ctx = Harness([ERROR])
    with pytest.raises(ValueError, match="required for live writes"):
        await route_errors.func(ctx, {"sentryProject": "app", "dryRun": False})
    assert ctx.calls == []


def test_composed_registration():
    assert len(app._registry.get_task_names()) == 37
    assert "incidents.routeErrors" in app._registry.get_task_names()
