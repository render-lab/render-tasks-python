"""Exercise the real pinned SDK's callback encoding and child-result decoding."""

import base64
import json

import pytest

# A private SDK model; it moved in render 1.11. Keep both so the test runs at the
# floor and the latest of the supported range.
try:
    from render.workflows._models.subtask import RunSubtaskResponse
except ImportError:  # render < 1.11
    from render.workflows._callback_models import RunSubtaskResponse  # type: ignore[no-redef]
from render.workflows.client import CallbackRequest, Status, TaskResultResponse, UDSClient
from render.workflows.context import WorkflowTaskContext

from examples.issue_digest.main import issue_digest
from examples.issue_triage.main import run_triage


@pytest.mark.parametrize("parent", [issue_digest, run_triage], ids=["digest", "triage"])
@pytest.mark.parametrize("count", [0, 1, 2])
async def test_examples_preserve_issue_lists_through_sdk(monkeypatch, parent, count):
    client = UDSClient("unused.sock")
    results = {}
    calls = []
    current_result = None
    issues = [
        {"number": i, "title": "Issue", "body": "Body", "url": "https://example.test"}
        for i in range(count)
    ]
    outputs = {
        "github.listNewIssues": issues,
        "llm.classify": {"labels": ["bug"], "model": "test"},
        "llm.summarize": {"summary": "Digest", "model": "test"},
        "slack.postMessage": {"delivered": False},
    }

    async def request(method, path, body):
        nonlocal current_result
        assert (method, path) == ("POST", "/callback")
        current_result = json.loads(base64.b64decode(body["complete"]["output"]))
        return {}

    async def start(subtask):
        calls.append(subtask.task_name)
        run_id = str(len(calls))
        await client.post_callback(CallbackRequest(Status.SUCCESS, outputs[subtask.task_name]))
        results[run_id] = current_result
        return RunSubtaskResponse(task_run_id=run_id)

    async def get_result(run_id):
        return TaskResultResponse(Status.SUCCESS, results[run_id])

    monkeypatch.setattr(client, "_request", request)
    monkeypatch.setattr(client, "_start_subtask", start)
    monkeypatch.setattr(client, "get_task_result", get_result)
    result = await parent.func(WorkflowTaskContext(client), {"repo": "o/r"})
    assert result["issuesProcessed"] == count
    assert calls.count("llm.classify") == (count if parent is run_triage else 0)
    assert "github.applyLabels" not in calls
