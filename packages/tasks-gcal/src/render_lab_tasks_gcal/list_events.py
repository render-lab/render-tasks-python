from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import CalEvent, ListEventsInput


async def list_events_impl(
    ctx: TaskContext, input: ListEventsInput, *, deps: Deps | None = None
) -> list[CalEvent]:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.list_events(input)


@app.task(name="gcal.listEvents", retry=GCAL_RETRY)
async def list_events(ctx: TaskContext, input: ListEventsInput) -> list[CalEvent]:
    return await list_events_impl(ctx, input)
