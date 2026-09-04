import importlib
import json
from pathlib import Path

import pytest
from render_lab_tasks_agent.client import AgentDeps, CompletionDeps, ToolBinding
from render_lab_tasks_agent.memory import MemoryDeps
from render_lab_tasks_agent.run_tool import RunToolDeps

CASES = json.loads((Path(__file__).parents[1] / "scripts/fixtures/batch5-agent.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
async def test_ts_contract(case):
    calls = []
    sdk = list(case["sdk"])

    async def invoke(method, *args):
        expected = sdk.pop(0)
        assert expected["method"] == method
        calls.append(json.loads(json.dumps({"method": method, "args": list(args)})))
        return expected["result"]

    async def complete(request):
        return await invoke("complete", request)

    async def step(request):
        return await invoke("step", request)

    class KV:
        async def get(self, key):
            return await invoke("get", key)

        async def set(self, key, value):
            return await invoke("set", key, value)

    deps = CompletionDeps(complete=complete)
    if case.get("injectPort") == "kv":
        deps = MemoryDeps(kv=KV())
    if "agentTools" in case:
        tools = {}
        for spec in case["agentTools"]:

            async def run(ctx, args, name=spec["name"]):
                return await invoke("tool:" + name, args)

            tools[spec["name"]] = ToolBinding(spec=spec, run=run)
        deps = (
            AgentDeps(step=step, tools=tools)
            if case["pythonExport"] == "loop"
            else RunToolDeps(tools=tools)
        )
    raw = getattr(
        importlib.import_module("render_lab_tasks_agent.tasks"), case["pythonExport"] + "_impl"
    )
    if "error" in case["expected"]:
        with pytest.raises(ValueError) as error:
            await raw(None, case["input"], deps=deps)
        assert str(error.value) == case["expected"]["error"]
    else:
        assert await raw(None, case["input"], deps=deps) == case["expected"]["output"]
    assert not sdk
    assert calls == case["expected"]["sdkCalls"]


async def test_default_loop_dispatches_wrapped_step():
    from render_lab_tasks_agent.loop import loop_impl
    from render_lab_tasks_agent.step import step

    class Context:
        async def run(self, definition, input):
            assert definition is step
            assert input["goal"] == "goal"
            return {"type": "final", "answer": "done", "model": "fixture"}

    assert (await loop_impl(Context(), {"goal": "goal"}))["answer"] == "done"


async def test_explicit_null_decision_defaults_match_typescript():
    from render_lab_tasks_agent.loop import loop_impl
    from render_lab_tasks_agent.run_tool import run_tool_impl

    seen = []

    async def run(ctx, args):
        seen.append(args)
        return "observed"

    spec = {"name": "lookup", "description": "lookup", "parameters": {}}
    binding = ToolBinding(spec=spec, run=run)
    actions = iter(
        [{"type": "tool", "tool": "lookup", "args": None}, {"type": "final", "answer": None}]
    )

    async def step(request):
        return next(actions)

    result = await loop_impl(
        None, {"goal": "test"}, deps=AgentDeps(step=step, tools={"lookup": binding})
    )
    assert result["answer"] == ""
    assert result["steps"][0]["args"] is None
    assert seen == [{}]
    await run_tool_impl(
        None, {"tool": "lookup", "args": None}, deps=RunToolDeps(tools={"lookup": binding})
    )
    assert seen == [{}, {}]
