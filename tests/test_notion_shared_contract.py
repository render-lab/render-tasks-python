"""Exercise the same Notion requests and results as the TypeScript suite."""

import hashlib
import json
from pathlib import Path

import httpx
import pytest
from render_lab_tasks_notion.client import Client

ROOT = Path(__file__).parents[1]
CONTRACT = ROOT / "contracts/notion.json"
CASES = json.loads(CONTRACT.read_text())


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
async def test_notion_contract(case):
    requests = []

    async def respond(request):
        expected = case["requests"][len(requests)]
        actual = {"method": request.method, "path": request.url.raw_path.decode()}
        if request.content:
            actual["body"] = json.loads(request.content)
        requests.append(actual)
        return httpx.Response(200, json=expected["response"])

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        client = Client(http, {"NOTION_TOKEN": "fixture"})
        operation = {
            "notion.pageToMarkdown": client.page_to_markdown,
            "notion.appendBlock": client.append_block,
            "notion.getPage": client.get_page,
        }[case["task"]]
        result = await operation(case["input"])
    assert requests == [
        {k: v for k, v in req.items() if k != "response"} for req in case["requests"]
    ]
    assert result == case["expected"]


def test_notion_fixture_revision():
    packages = json.loads((ROOT / "parity.json").read_text())["packages"]
    notion = next(p for p in packages if p["pythonDistribution"] == "render-lab-tasks-notion")
    assert notion["sharedContract"] == {
        "path": "contracts/notion.json",
        "sha256": hashlib.sha256(CONTRACT.read_bytes()).hexdigest(),
    }
