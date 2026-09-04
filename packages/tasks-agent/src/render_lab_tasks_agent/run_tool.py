from dataclasses import dataclass, field

from render import TaskContext
from render_lab_tasks_core.http import nullish

from ._app import app
from .client import ToolBinding, tool_registry
from .retry import AGENT_RETRY
from .types import RunToolInput, RunToolResult


@dataclass(frozen=True)
class RunToolDeps:
    tools: dict[str, ToolBinding] = field(default_factory=lambda: tool_registry)


async def run_tool_impl(
    ctx: TaskContext, input: RunToolInput, *, deps: RunToolDeps | None = None
) -> RunToolResult:
    tools = (deps or RunToolDeps()).tools
    if input["tool"] not in tools:
        raise ValueError(
            f'agent.runTool: unknown tool "{input["tool"]}". Register it with '
            f"registerAgentTool(...) before calling it."
        )
    output = await tools[input["tool"]].run(ctx, nullish(input.get("args"), {}))
    if not isinstance(output, str):
        raise TypeError("Agent tools must return a string observation")
    return {"tool": input["tool"], "output": output}


@app.task(name="agent.runTool", retry=AGENT_RETRY)
async def run_tool(ctx: TaskContext, input: RunToolInput) -> RunToolResult:
    return await run_tool_impl(ctx, input)
