import importlib
import inspect
import json
import subprocess
import sys
from pathlib import Path

import pytest
from render import Workflows
from render_lab_tasks_github.tasks import app as github_app
from render_lab_tasks_llm.tasks import app as llm_app
from render_lab_tasks_slack.tasks import app as slack_app

from examples.issue_digest.main import app


def test_combined_registration_and_retry_contract():
    # SDK-specific inspection stays in tests, not in production task packages.
    assert set(app._registry.get_task_names()) == (
        set(github_app._registry.get_task_names())
        | set(slack_app._registry.get_task_names())
        | {"example.issueDigest"}
    )
    for name, retries in [
        ("github.listNewIssues", 3),
        ("github.applyLabels", 3),
        ("slack.postMessage", 0),
    ]:
        task = app._registry.get_task(name)
        assert list(inspect.signature(task.func).parameters) == ["ctx", "input"]
        assert task.options.retry.max_retries == retries
        assert task.options.retry.wait_duration_ms == 1000
        assert task.options.retry.backoff_scaling == (2 if retries else 1)


def test_duplicate_pack_is_rejected():
    with pytest.raises(ValueError, match="defined in multiple apps"):
        Workflows.from_workflows(github_app, slack_app, github_app)


@pytest.mark.parametrize("pack", ["github", "slack", "llm"])
def test_fresh_root_import_is_inert(pack):
    code = f"""
import os, sys
class ForbiddenEnvironment:
    def __getattr__(self, name):
        raise AssertionError('environment accessed during import')
    def __getitem__(self, key):
        raise AssertionError('environment accessed during import')
os.environ = ForbiddenEnvironment()
import render_lab_tasks_{pack}
assert 'render' not in sys.modules
assert 'httpx' not in sys.modules
assert 'render_lab_tasks_{pack}._app' not in sys.modules
"""
    subprocess.run([sys.executable, "-I", "-c", code], check=True)


def test_parity_inventory_matches_registered_exports():
    manifest = json.loads((Path(__file__).resolve().parents[1] / "parity.json").read_text())
    implemented = {}
    apps = []
    for pack in manifest["packages"]:
        if pack["version"] and pack["tasks"]:
            apps.append(importlib.import_module(f"{pack['pythonImport']}.tasks").app)
        for name, task in pack["tasks"].items():
            if task["status"] == "implemented":
                module = importlib.import_module(f"{pack['pythonImport']}.tasks")
                definition = getattr(module, task["pythonExport"])
                assert definition.name == name
                implemented[name] = task
    assert set(implemented) == set(Workflows.from_workflows(*apps)._registry.get_task_names())
    assert len(manifest["packages"]) == 51
    assert sum(len(pack["tasks"]) for pack in manifest["packages"]) == 520


def test_llm_registration_and_retry_contract():
    assert len(llm_app._registry.get_task_names()) == 13
    for name in llm_app._registry.get_task_names():
        task = llm_app._registry.get_task(name)
        assert list(inspect.signature(task.func).parameters) == (
            ["ctx"] if name == "llm.openCostLedger" else ["ctx", "input"]
        )
        assert task.options.retry.max_retries == 5
        assert task.options.retry.wait_duration_ms == 2000
        assert task.options.retry.backoff_scaling == 2


def test_side_effecting_parents_have_no_automatic_retries():
    from render_lab_tasks_agent.tasks import app as agent
    from render_lab_tasks_render.tasks import app as control

    assert agent._registry.get_task("agent.loop").options.retry.max_retries == 0
    assert control._registry.get_task("render.provisionService").options.retry.max_retries == 0
    assert control._registry.get_task("render.awaitDeploy").options.retry.max_retries > 0


@pytest.mark.parametrize(
    "name",
    [
        "gmail.send",
        "gmail.reply",
        "gmail.forward",
        "slack.postMessage",
        "slack.uploadFile",
        "notion.appendBlock",
        "render.triggerDeploy",
    ],
)
def test_uncertain_writes_do_not_retry(name):
    pack = name.split(".")[0]
    tasks = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    assert tasks.app._registry.get_task(name).options.retry.max_retries == 0
