"""Task prompts and results compared with executed TypeScript implementations."""

import importlib
import json
from pathlib import Path

import pytest
from render_lab_tasks_llm.chat import LlmDeps
from render_lab_tasks_llm.cost_report import CostReportDeps
from render_lab_tasks_llm.embedding import EmbedDeps
from render_lab_tasks_llm.skill_core import SkillDeps, clear_skill_cache

CASES = json.loads((Path(__file__).parents[1] / "scripts/fixtures/batch5-llm.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
async def test_ts_contract(case):
    calls = []
    sdk = list(case["sdk"])

    async def invoke(method, *args):
        expected = sdk.pop(0)
        assert expected["method"] == method
        calls.append({"method": method, "args": list(args)})
        return expected["result"]

    async def chat(request):
        return await invoke("chat", request)

    async def structured(request):
        return await invoke("structured", request)

    async def embed(request):
        return await invoke("embed", request)

    class Ledger:
        async def list_range(self, key):
            return await invoke("listRange", key)

        async def delete(self, keys):
            return await invoke("del", keys)

    deps = LlmDeps(chat=chat, structured=structured)
    if case["pythonExport"] == "embed":
        deps = EmbedDeps(embed=embed)
    if case["pythonExport"] == "cost_report":
        deps = CostReportDeps(cost_ledger=Ledger())
    if case["pythonExport"] == "load_skill":
        clear_skill_cache()

        async def fetch(url):
            assert url == case["input"]["source"]
            return case["responses"][0]["text"]

        deps = SkillDeps(fetch_text=fetch)
    tasks = importlib.import_module("render_lab_tasks_llm.tasks")
    raw = getattr(tasks, case["pythonExport"] + "_impl")
    if "error" in case["expected"]:
        with pytest.raises(ValueError) as error:
            await raw(None, case["input"], deps=deps)
        assert str(error.value) == case["expected"]["error"]
    else:
        assert await raw(None, case["input"], deps=deps) == case["expected"]["output"]
    assert not sdk
    assert calls == case["expected"]["sdkCalls"]


@pytest.mark.parametrize(
    "prefix,key,host",
    [
        ("openai", "OPENAI_API_KEY", "api.openai.com"),
        ("google", "GEMINI_API_KEY", "generativelanguage.googleapis.com"),
    ],
)
async def test_structured_and_embedding_wire(prefix, key, host):
    import httpx
    from render_lab_tasks_llm.embedding import embed_texts
    from render_lab_tasks_llm.structured import structured

    calls = []

    def handle(request):
        calls.append(request)
        assert request.url.host == host
        assert request.headers["authorization"] == "Bearer fixture"
        body = json.loads(request.content)
        assert body["model"] == "test"
        if request.url.path.endswith("/embeddings"):
            assert body["input"] == ["a", "b"]
            return httpx.Response(
                200,
                json={
                    "data": [{"index": 1, "embedding": [2]}, {"index": 0, "embedding": [1]}],
                    "model": "test",
                    "object": "list",
                    "usage": {"prompt_tokens": 4, "total_tokens": 4},
                },
            )
        assert body["tool_choice"] == {"type": "function", "function": {"name": "emit"}}
        assert body["tools"][0]["function"]["parameters"] == {"type": "object"}
        assert not body.get("stream")
        assert body["max_tokens" if prefix == "google" else "max_completion_tokens"] == 1024
        return httpx.Response(
            200,
            json={
                "id": "c1",
                "created": 0,
                "object": "chat.completion",
                "model": "test",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "tool_calls": [
                                {
                                    "id": "t1",
                                    "type": "function",
                                    "function": {"name": "emit", "arguments": '{"ok":true}'},
                                }
                            ],
                        },
                    }
                ],
                "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 9},
            },
        )

    transport = httpx.MockTransport(handle)
    result = await structured(
        {
            "model": prefix + "/test",
            "messages": [{"role": "user", "content": "hi"}],
            "schema": {"type": "object"},
        },
        env={key: "fixture"},
        transport=transport,
    )
    assert result["data"] == {"ok": True}
    assert result["usage"] == {"inputTokens": 3, "outputTokens": 6}
    result = await embed_texts(
        {"model": prefix + "/test", "texts": ["a", "b"]},
        env={key: "fixture"},
        transport=httpx.MockTransport(handle),
    )
    assert result["embeddings"] == [[1], [2]]
    assert len(calls) == 2


async def test_skill_composition_and_cached_file():
    from render_lab_tasks_llm.skill_core import compose_system_with_skills
    from render_lab_tasks_llm.tasks import complete_impl

    reads = []
    clear_skill_cache()

    async def read(path):
        reads.append(path)
        return "---\nname: test\ndescription: Test\n---\nInstructions"

    deps = SkillDeps(read_text_file=read)
    expected = "# Skill: test\n\n---\nname: test\ndescription: Test\n---\nInstructions\n\nCaller"
    assert await compose_system_with_skills(None, ["file:SKILL.md"], "Caller", deps) == expected
    assert await compose_system_with_skills(None, ["file:SKILL.md"], "Caller", deps) == expected
    assert reads == ["SKILL.md"]

    async def chat(request):
        assert request["system"] == expected
        return {"text": "ok", "model": "test", "provider": "openai"}

    assert await complete_impl(
        None,
        {"prompt": "hi", "skills": ["file:SKILL.md"], "system": "Caller"},
        deps=LlmDeps(chat=chat, skills=deps),
    ) == {"text": "ok", "model": "test"}


@pytest.mark.parametrize("arguments", ['{"x":NaN}', '{"x":[Infinity]}', '{"x":1e999}'])
async def test_structured_rejects_nonfinite_values(arguments):
    import httpx
    from render_lab_tasks_llm.structured import structured

    def handle(request):
        return httpx.Response(
            200,
            json={
                "id": "c1",
                "created": 0,
                "object": "chat.completion",
                "model": "test",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "tool_calls",
                        "message": {
                            "role": "assistant",
                            "tool_calls": [
                                {
                                    "id": "t1",
                                    "type": "function",
                                    "function": {"name": "emit", "arguments": arguments},
                                }
                            ],
                        },
                    }
                ],
            },
        )

    with pytest.raises(ValueError):
        await structured(
            {"model": "openai/test", "messages": [], "schema": {}},
            env={"OPENAI_API_KEY": "fixture"},
            transport=httpx.MockTransport(handle),
        )


async def test_embedding_without_usage():
    import httpx
    from render_lab_tasks_llm.embedding import embed_texts

    result = await embed_texts(
        {"model": "openai/test", "texts": ["a"]},
        env={"OPENAI_API_KEY": "fixture"},
        transport=httpx.MockTransport(
            lambda _: httpx.Response(
                200,
                json={
                    "data": [{"index": 0, "embedding": [1.0]}],
                    "model": "test",
                    "object": "list",
                },
            )
        ),
    )
    assert result == {"embeddings": [[1.0]], "model": "test", "usage": {}}
