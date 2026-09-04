from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import AddToListInput, AddToListResult


async def add_to_list_impl(
    ctx: TaskContext, input: AddToListInput, *, deps: Deps | None = None
) -> AddToListResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.add_to_list(input)


@app.task(name="hubspot.addToList", retry=HUBSPOT_RETRY)
async def add_to_list(ctx: TaskContext, input: AddToListInput) -> AddToListResult:
    return await add_to_list_impl(ctx, input)
