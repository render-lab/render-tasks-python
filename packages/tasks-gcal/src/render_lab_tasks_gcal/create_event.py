from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import CalEvent, CreateEventInput


async def create_event_impl(
    ctx: TaskContext, input: CreateEventInput, *, deps: Deps | None = None
) -> CalEvent:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.create_event(input)


@app.task(name="gcal.createEvent", retry=GCAL_RETRY)
async def create_event(ctx: TaskContext, input: CreateEventInput) -> CalEvent:
    return await create_event_impl(ctx, input)
