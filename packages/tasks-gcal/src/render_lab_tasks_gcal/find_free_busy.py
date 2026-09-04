from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import FindFreeBusyInput, FreeBusyCalendar


async def find_free_busy_impl(
    ctx: TaskContext, input: FindFreeBusyInput, *, deps: Deps | None = None
) -> list[FreeBusyCalendar]:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.find_free_busy(input)


@app.task(name="gcal.findFreeBusy", retry=GCAL_RETRY)
async def find_free_busy(ctx: TaskContext, input: FindFreeBusyInput) -> list[FreeBusyCalendar]:
    return await find_free_busy_impl(ctx, input)
