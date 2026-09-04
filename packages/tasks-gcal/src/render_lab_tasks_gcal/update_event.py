from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import CalEvent, UpdateEventInput


async def update_event_impl(
    ctx: TaskContext, input: UpdateEventInput, *, deps: Deps | None = None
) -> CalEvent:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.update_event(input)


@app.task(name="gcal.updateEvent", retry=GCAL_RETRY)
async def update_event(ctx: TaskContext, input: UpdateEventInput) -> CalEvent:
    return await update_event_impl(ctx, input)
