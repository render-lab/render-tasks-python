from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_RETRY
from .types import EventPage, SearchEventsInput


async def search_events_impl(
    ctx: TaskContext, input: SearchEventsInput, *, deps: Deps | None = None
) -> EventPage:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.search_events(input)


@app.task(name="datadog.searchEvents", retry=DATADOG_RETRY)
async def search_events(ctx: TaskContext, input: SearchEventsInput) -> EventPage:
    return await search_events_impl(ctx, input)
