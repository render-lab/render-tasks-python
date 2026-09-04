import inspect
import json
from unittest.mock import AsyncMock

from render_lab_tasks_github.client import GitHubDeps
from render_lab_tasks_github.tasks import list_new_issues, list_new_issues_impl
from render_lab_tasks_slack.client import SlackDeps
from render_lab_tasks_slack.tasks import post_message, post_message_impl

from examples.issue_digest.main import issue_digest


async def test_composition_crosses_real_impls_with_injected_ports(ctx):
    github = AsyncMock()
    github.list_issues.return_value = [
        {
            "number": 7,
            "title": "A bug",
            "body": "Details",
            "url": "https://github.com/o/r/issues/7",
            "labels": [],
            "createdAt": "2026-09-01T00:00:00Z",
            "author": "octocat",
        }
    ]
    slack = AsyncMock()
    slack.post.return_value = True
    calls = []

    class Context:
        async def run(self, task, input):
            calls.append(task.name)
            # Round-trip task input/output to catch accidental non-JSON values.
            input = json.loads(json.dumps(input))
            if task is list_new_issues:
                result = await list_new_issues_impl(ctx, input, deps=GitHubDeps(github))
            elif task is post_message:
                result = await post_message_impl(ctx, input, deps=SlackDeps(slack))
            else:
                raise AssertionError(f"Unexpected task {task.name}")
            return json.loads(json.dumps(result))

    result = await issue_digest.func(
        Context(), {"repo": "o/r", "limit": 2, "channel": "C1", "sinceISO": "2026-09-01T00:00:00Z"}
    )
    assert result == {"repo": "o/r", "issuesProcessed": 1, "digestDelivered": True}
    assert calls == ["github.listNewIssues", "slack.postMessage"]
    github.list_issues.assert_awaited_once_with("o", "r", "2026-09-01T00:00:00Z", 2)
    payload = slack.post.await_args.args[0]
    assert payload["channel"] == "C1"
    assert "#7" in payload["blocks"][-1]["text"]["text"]


async def test_real_wrappers_zero_limit_and_console(capsys):
    class Context:
        async def run(self, task, *args):
            result = task.func(self, *args)
            return await result if inspect.isawaitable(result) else result

    result = await issue_digest.func(Context(), {"repo": "o/r", "limit": 0})
    assert result == {"repo": "o/r", "issuesProcessed": 0, "digestDelivered": False}
    assert "[slack] o/r: 0 open issues" in capsys.readouterr().out
