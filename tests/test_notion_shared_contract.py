"""Exercise the same Notion requests and results as the TypeScript suite."""

import hashlib
import json
from pathlib import Path

import httpx
import pytest
from render_lab_tasks_core.http import ApiError
from render_lab_tasks_notion import tasks
from render_lab_tasks_notion.client import Client, Deps

ROOT = Path(__file__).parents[1]
CONTRACT = ROOT / "contracts/notion.json"
CASES = json.loads(CONTRACT.read_text())

OPERATIONS = {
    "notion.pageToMarkdown": tasks.page_to_markdown_impl,
    "notion.appendBlock": tasks.append_block_impl,
    "notion.getPage": tasks.get_page_impl,
}


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
async def test_notion_contract(case):
    requests = []

    async def respond(request):
        expected = case["requests"][len(requests)]
        actual = {"method": request.method, "path": request.url.raw_path.decode()}
        if request.content:
            actual["body"] = json.loads(request.content)
        requests.append(actual)
        return httpx.Response(expected.get("status", 200), json=expected["response"])

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        client = Client(http, {"NOTION_TOKEN": "fixture"})
        operation = OPERATIONS[case["task"]]
        call = operation(None, case["input"], deps=Deps(notion=client))
        if "error" in case:
            with pytest.raises(ApiError) as error:
                await call
            assert error.value.status == case["error"]["status"]
            assert case["error"]["detail"] in str(error.value)
        else:
            assert await call == case["expected"]
    assert requests == [
        {k: v for k, v in req.items() if k not in ("response", "status")}
        for req in case["requests"]
    ]
    retry = tasks.app._registry.get_task(case["task"]).options.retry
    assert [retry.max_retries, retry.wait_duration_ms, retry.backoff_scaling] == case["retry"]


def test_notion_fixture_revision():
    assert {case["task"] for case in CASES} == set(OPERATIONS)
    packages = json.loads((ROOT / "parity.json").read_text())["packages"]
    notion = next(p for p in packages if p["pythonDistribution"] == "render-lab-tasks-notion")
    assert notion["sharedContract"] == {
        "path": "contracts/notion.json",
        "sha256": hashlib.sha256(CONTRACT.read_bytes()).hexdigest(),
    }
