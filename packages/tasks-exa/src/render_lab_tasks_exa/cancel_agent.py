from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_CANCEL_RETRY
from .types import CancelAgentInput, CancelAgentResult


async def cancel_agent_impl(
    ctx: TaskContext, input: CancelAgentInput, *, deps: Deps | None = None
) -> CancelAgentResult:
    async with dependencies(deps) as resolved:
        return await resolved.exa.cancel_agent(input)


@app.task(name="exa.cancelAgent", retry=EXA_CANCEL_RETRY)
async def cancel_agent(ctx: TaskContext, input: CancelAgentInput) -> CancelAgentResult:
    return await cancel_agent_impl(ctx, input)
