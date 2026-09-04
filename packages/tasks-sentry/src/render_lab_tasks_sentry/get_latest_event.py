from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import GetLatestEventInput, SentryEvent


async def get_latest_event_impl(
    ctx: TaskContext, input: GetLatestEventInput, *, deps: Deps | None = None
) -> SentryEvent:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.get_latest_event(input)


@app.task(name="sentry.getLatestEvent", retry=SENTRY_RETRY)
async def get_latest_event(ctx: TaskContext, input: GetLatestEventInput) -> SentryEvent:
    return await get_latest_event_impl(ctx, input)
