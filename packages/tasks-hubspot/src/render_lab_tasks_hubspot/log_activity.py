from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import LogActivityInput, LogActivityResult


async def log_activity_impl(
    ctx: TaskContext, input: LogActivityInput, *, deps: Deps | None = None
) -> LogActivityResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.log_activity(input)


@app.task(name="hubspot.logActivity", retry=HUBSPOT_RETRY)
async def log_activity(ctx: TaskContext, input: LogActivityInput) -> LogActivityResult:
    return await log_activity_impl(ctx, input)
