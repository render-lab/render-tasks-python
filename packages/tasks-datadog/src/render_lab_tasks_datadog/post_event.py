from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_NO_RETRY
from .types import EventDTO, PostEventInput


async def post_event_impl(
    ctx: TaskContext, input: PostEventInput, *, deps: Deps | None = None
) -> EventDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.post_event(input)


@app.task(name="datadog.postEvent", retry=DATADOG_NO_RETRY)
async def post_event(ctx: TaskContext, input: PostEventInput) -> EventDTO:
    return await post_event_impl(ctx, input)
