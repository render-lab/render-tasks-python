from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import IssueDetail, SetPriorityInput


async def set_priority_impl(
    ctx: TaskContext, input: SetPriorityInput, *, deps: Deps | None = None
) -> IssueDetail:
    async with dependencies(deps) as resolved:
        return await resolved.linear.set_priority(input)


@app.task(name="linear.setPriority", retry=LINEAR_RETRY)
async def set_priority(ctx: TaskContext, input: SetPriorityInput) -> IssueDetail:
    return await set_priority_impl(ctx, input)
