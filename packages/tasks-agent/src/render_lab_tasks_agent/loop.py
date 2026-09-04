from render import TaskContext
from render_lab_tasks_core.http import nullish

from ._app import app
from .client import AgentDeps, agent_deps
from .retry import AGENT_RETRY
from .types import AgentStepRecord, LoopInput, LoopResult, StepInput


async def loop_impl(
    ctx: TaskContext, input: LoopInput, *, deps: AgentDeps | None = None
) -> LoopResult:
    resolved = agent_deps(ctx, deps)
    tools = (
        {name: resolved.tools[name] for name in input["toolNames"] if name in resolved.tools}
        if input.get("toolNames") is not None
        else resolved.tools
    )
    specs = [binding.spec for binding in tools.values()]
    history: list[AgentStepRecord] = []
    last = ""
    i = 0
    while i < nullish(input.get("maxSteps"), 10):
        i += 1
        request: StepInput = {"goal": input["goal"], "history": history.copy(), "tools": specs}
        if "system" in input:
            request["system"] = input["system"]
        if "model" in input:
            request["model"] = input["model"]
        if "ledger" in input:
            request["ledger"] = input["ledger"]
        action = await resolved.step(request)
        if action["type"] == "final":
            return {
                "answer": nullish(action.get("answer"), ""),
                "steps": history,
                "stepCount": len(history),
                "stoppedReason": "final",
            }
        name = nullish(action.get("tool"), "")
        record: AgentStepRecord = {"tool": name}
        if "thought" in action:
            record["thought"] = action["thought"]
        if "args" in action:
            record["args"] = action["args"]
        if name not in tools:
            record["observation"] = f'error: unknown tool "{name}"'
        else:
            last = await tools[name].run(ctx, nullish(action.get("args"), {}))
            if not isinstance(last, str):
                raise TypeError("Agent tools must return a string observation")
            record["observation"] = last
        history.append(record)
    return {
        "answer": last,
        "steps": history,
        "stepCount": len(history),
        "stoppedReason": "maxSteps",
    }


@app.task(name="agent.loop", retry=AGENT_RETRY)
async def loop(ctx: TaskContext, input: LoopInput) -> LoopResult:
    return await loop_impl(ctx, input)
