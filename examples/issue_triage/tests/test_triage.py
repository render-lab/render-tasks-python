import asyncio
import json
from unittest.mock import AsyncMock

import pytest
from render_lab_tasks_github.client import GitHubDeps
from render_lab_tasks_github.tasks import apply_labels_impl, list_new_issues_impl
from render_lab_tasks_llm.chat import LlmDeps
from render_lab_tasks_llm.tasks import classify_impl, summarize_impl
from render_lab_tasks_slack.client import SlackDeps
from render_lab_tasks_slack.tasks import post_message_impl

from examples.issue_triage.config import load_config
from examples.issue_triage.main import app, run_triage


def issue(number):
    return {
        "number": number,
        "title": f"Issue {number}",
        "body": "Broken documentation",
        "url": f"https://github.com/o/r/issues/{number}",
        "labels": [],
        "createdAt": "2026-09-04T00:00:00Z",
        "author": "fixture",
    }


class Harness:
    def __init__(self, ctx, issues, *, fail_classify=False):
        self.ctx = ctx
        self.calls = []
        self.github = AsyncMock()
        self.github.list_issues.return_value = issues
        self.slack = AsyncMock()
        self.slack.post.return_value = True
        self.started = 0
        self.release = asyncio.Event()
        self.fail_classify = fail_classify
        self.expected = len(issues)

    async def chat(self, request):
        if "classifier" in request["system"]:
            self.started += 1
            if self.started == self.expected:
                self.release.set()
            await asyncio.wait_for(self.release.wait(), 2)
            if self.fail_classify:
                raise RuntimeError("provider failed")
            prompt = request["messages"][0]["content"]
            text = '{"labels":["bug","bug","invented"]}' if "Issue 1" in prompt else '{"labels":[]}'
        else:
            text = "  A digest.  "
        return {"text": text, "model": "test", "provider": "openai"}

    async def run(self, task, input):
        self.calls.append((task.name, json.loads(json.dumps(input))))
        if task.name == "github.listNewIssues":
            result = await list_new_issues_impl(self.ctx, input, deps=GitHubDeps(self.github))
        elif task.name == "github.applyLabels":
            result = await apply_labels_impl(self.ctx, input, deps=GitHubDeps(self.github))
        elif task.name == "llm.classify":
            result = await classify_impl(self.ctx, input, deps=LlmDeps(chat=self.chat))
        elif task.name == "llm.summarize":
            result = await summarize_impl(self.ctx, input, deps=LlmDeps(chat=self.chat))
        elif task.name == "slack.postMessage":
            result = await post_message_impl(self.ctx, input, deps=SlackDeps(self.slack))
        else:
            raise AssertionError(task.name)
        return json.loads(json.dumps(result))


@pytest.mark.parametrize("dry_run", [True, False])
async def test_full_composition_and_dry_run(ctx, dry_run):
    harness = Harness(ctx, [issue(1), issue(2)])
    result = await run_triage.func(harness, {"repo": "o/r", "dryRun": dry_run})
    assert result == {
        "repo": "o/r",
        "issuesProcessed": 2,
        "dryRun": dry_run,
        "labelsApplied": 0 if dry_run else 1,
        "digestDelivered": True,
        "perIssue": [
            {"number": 1, "title": "Issue 1", "labels": ["bug"]},
            {"number": 2, "title": "Issue 2", "labels": []},
        ],
    }
    assert harness.started == 2  # Barrier ensures both classification calls ran concurrently.
    if dry_run:
        harness.github.add_labels.assert_not_awaited()
    else:
        harness.github.add_labels.assert_awaited_once_with("o", "r", 1, ["bug"])
    assert harness.calls[-2][0] == "llm.summarize"
    assert harness.calls[-1][0] == "slack.postMessage"
    assert "#2 Issue 2 -> [unlabeled]" in harness.calls[-2][1]["text"]


async def test_default_dry_run_does_not_write(ctx):
    harness = Harness(ctx, [issue(1)])
    result = await run_triage.func(harness, {"repo": "o/r"})
    assert result["dryRun"] is True
    harness.github.add_labels.assert_not_awaited()


async def test_empty_issues_skip_llm_and_writes(ctx):
    harness = Harness(ctx, [])
    result = await run_triage.func(harness, {"repo": "o/r", "dryRun": False})
    assert result["issuesProcessed"] == 0
    assert [name for name, _ in harness.calls] == ["github.listNewIssues", "slack.postMessage"]
    harness.github.add_labels.assert_not_awaited()


async def test_classification_failure_prevents_writes_and_digest(ctx):
    harness = Harness(ctx, [issue(1), issue(2)], fail_classify=True)
    with pytest.raises(RuntimeError, match="provider failed"):
        await run_triage.func(harness, {"repo": "o/r", "dryRun": False})
    harness.github.add_labels.assert_not_awaited()
    harness.slack.post.assert_not_awaited()


def test_config_precedence_nulls_and_false():
    config = load_config(
        {
            "repo": "input/repo",
            "maxIssues": 0,
            "labels": [],
            "dryRun": False,
            "maxLabelsPerIssue": None,
            "model": None,
        },
        {
            "TRIAGE_REPO": "env/repo",
            "TRIAGE_MAX_ISSUES": "8",
            "TRIAGE_MAX_LABELS": "2",
            "LLM_MODEL": "openai/env",
            "SLACK_CHANNEL": "C1",
            "DRY_RUN": "true",
        },
    )
    assert config.repo == "input/repo"
    assert config.max_issues == 0
    assert config.max_labels_per_issue == 2
    assert config.labels == []
    assert config.dry_run is False
    assert config.model == "openai/env"
    assert config.slack_channel == "C1"


@pytest.mark.parametrize("value,expected", [(None, True), ("false", False), ("FALSE", True)])
def test_env_dry_run_matches_ts(value, expected):
    env = {"TRIAGE_REPO": "o/r"}
    if value is not None:
        env["DRY_RUN"] = value
    assert load_config(None, env).dry_run is expected


def test_invalid_config_and_mutable_defaults():
    with pytest.raises(ValueError, match="No repo"):
        load_config({}, {})
    with pytest.raises(ValueError, match="boolean"):
        load_config({"repo": "o/r", "dryRun": "false"}, {})
    with pytest.raises(ValueError, match="nonnegative"):
        load_config({"repo": "o/r", "maxIssues": -1}, {})
    first = load_config({"repo": "o/r"}, {})
    first.labels[0]["name"] = "changed"
    second = load_config({"repo": "o/r"}, {"TRIAGE_MAX_ISSUES": "invalid"})
    assert second.labels[0]["name"] == "bug"
    assert second.max_issues == 20


def test_registration_includes_all_children():
    from render_lab_tasks_github.tasks import app as github_app
    from render_lab_tasks_llm.tasks import app as llm_app
    from render_lab_tasks_slack.tasks import app as slack_app

    expected = {"triage.runTriage"}
    for child in [github_app, llm_app, slack_app]:
        expected.update(child._registry.get_task_names())
    assert set(app._registry.get_task_names()) == expected
    assert {
        "github.listNewIssues",
        "github.applyLabels",
        "llm.classify",
        "llm.summarize",
        "slack.postMessage",
    } <= expected


@pytest.mark.parametrize("variable", ["TRIAGE_MAX_ISSUES", "TRIAGE_MAX_LABELS"])
def test_fractional_env_counts_are_rejected(variable):
    with pytest.raises(ValueError, match="integer"):
        load_config({"repo": "o/r"}, {variable: "0.5"})
