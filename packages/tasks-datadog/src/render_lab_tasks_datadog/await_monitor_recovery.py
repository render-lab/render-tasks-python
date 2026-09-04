from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_AWAIT_RETRY
from .types import AwaitMonitorRecoveryInput, AwaitMonitorRecoveryResult


async def await_monitor_recovery_impl(
    ctx: TaskContext, input: AwaitMonitorRecoveryInput, *, deps: Deps | None = None
) -> AwaitMonitorRecoveryResult:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.await_monitor_recovery(input)


@app.task(name="datadog.awaitMonitorRecovery", retry=DATADOG_AWAIT_RETRY)
async def await_monitor_recovery(
    ctx: TaskContext, input: AwaitMonitorRecoveryInput
) -> AwaitMonitorRecoveryResult:
    return await await_monitor_recovery_impl(ctx, input)
