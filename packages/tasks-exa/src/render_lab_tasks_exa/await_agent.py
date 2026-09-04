from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_AWAIT_RETRY
from .types import AgentResult, AwaitAgentInput


async def await_agent_impl(
    ctx: TaskContext, input: AwaitAgentInput, *, deps: Deps | None = None
) -> AgentResult:
    async with dependencies(deps) as resolved:
        return await resolved.exa.await_agent(input)


@app.task(name="exa.awaitAgent", retry=EXA_AWAIT_RETRY)
async def await_agent(ctx: TaskContext, input: AwaitAgentInput) -> AgentResult:
    return await await_agent_impl(ctx, input)
