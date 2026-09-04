from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_RETRY
from .types import CancelDowntimeInput, CancelDowntimeResult


async def cancel_downtime_impl(
    ctx: TaskContext, input: CancelDowntimeInput, *, deps: Deps | None = None
) -> CancelDowntimeResult:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.cancel_downtime(input)


@app.task(name="datadog.cancelDowntime", retry=DATADOG_RETRY)
async def cancel_downtime(ctx: TaskContext, input: CancelDowntimeInput) -> CancelDowntimeResult:
    return await cancel_downtime_impl(ctx, input)
