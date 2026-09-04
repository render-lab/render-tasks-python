from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import ListEventsInput, SentryEvent


async def list_events_impl(
    ctx: TaskContext, input: ListEventsInput, *, deps: Deps | None = None
) -> list[SentryEvent]:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.list_events(input)


@app.task(name="sentry.listEvents", retry=SENTRY_RETRY)
async def list_events(ctx: TaskContext, input: ListEventsInput) -> list[SentryEvent]:
    return await list_events_impl(ctx, input)
