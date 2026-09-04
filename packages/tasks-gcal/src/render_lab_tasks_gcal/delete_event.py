from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import DeleteEventInput, DeleteEventResult


async def delete_event_impl(
    ctx: TaskContext, input: DeleteEventInput, *, deps: Deps | None = None
) -> DeleteEventResult:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.delete_event(input)


@app.task(name="gcal.deleteEvent", retry=GCAL_RETRY)
async def delete_event(ctx: TaskContext, input: DeleteEventInput) -> DeleteEventResult:
    return await delete_event_impl(ctx, input)
