from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_CREATE_RETRY
from .types import AgentRunRef, StartAgentInput


async def start_agent_impl(
    ctx: TaskContext, input: StartAgentInput, *, deps: Deps | None = None
) -> AgentRunRef:
    async with dependencies(deps) as resolved:
        return await resolved.exa.start_agent(input)


@app.task(name="exa.startAgent", retry=EXA_CREATE_RETRY)
async def start_agent(ctx: TaskContext, input: StartAgentInput) -> AgentRunRef:
    return await start_agent_impl(ctx, input)
