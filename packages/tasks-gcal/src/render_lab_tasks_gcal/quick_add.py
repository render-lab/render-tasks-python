from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import CalEvent, QuickAddInput


async def quick_add_impl(
    ctx: TaskContext, input: QuickAddInput, *, deps: Deps | None = None
) -> CalEvent:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.quick_add(input)


@app.task(name="gcal.quickAdd", retry=GCAL_RETRY)
async def quick_add(ctx: TaskContext, input: QuickAddInput) -> CalEvent:
    return await quick_add_impl(ctx, input)
