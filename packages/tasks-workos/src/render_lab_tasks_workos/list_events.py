from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import ListEventsInput, Page, WorkOSEventDTO


async def list_events_impl(
    ctx: TaskContext, input: ListEventsInput, *, deps: Deps | None = None
) -> Page[WorkOSEventDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.workos.list_events(input)


@app.task(name="workos.listEvents", retry=WORKOS_RETRY)
async def list_events(ctx: TaskContext, input: ListEventsInput) -> Page[WorkOSEventDTO]:
    return await list_events_impl(ctx, input)
