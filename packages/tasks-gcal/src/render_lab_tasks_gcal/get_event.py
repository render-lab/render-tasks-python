from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import CalEvent, GetEventInput


async def get_event_impl(
    ctx: TaskContext, input: GetEventInput, *, deps: Deps | None = None
) -> CalEvent:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.get_event(input)


@app.task(name="gcal.getEvent", retry=GCAL_RETRY)
async def get_event(ctx: TaskContext, input: GetEventInput) -> CalEvent:
    return await get_event_impl(ctx, input)
