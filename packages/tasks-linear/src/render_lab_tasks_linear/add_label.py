from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import AddLabelInput, IssueDetail


async def add_label_impl(
    ctx: TaskContext, input: AddLabelInput, *, deps: Deps | None = None
) -> IssueDetail:
    async with dependencies(deps) as resolved:
        return await resolved.linear.add_label(input)


@app.task(name="linear.addLabel", retry=LINEAR_RETRY)
async def add_label(ctx: TaskContext, input: AddLabelInput) -> IssueDetail:
    return await add_label_impl(ctx, input)
