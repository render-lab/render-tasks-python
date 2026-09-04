from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_READ_RETRY
from .types import GetSessionLogsInput, GetSessionLogsResult


async def get_session_logs_impl(
    ctx: TaskContext, input: GetSessionLogsInput, *, deps: Deps | None = None
) -> GetSessionLogsResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.get_session_logs(input)


@app.task(name="browserbase.getSessionLogs", retry=BROWSERBASE_READ_RETRY)
async def get_session_logs(ctx: TaskContext, input: GetSessionLogsInput) -> GetSessionLogsResult:
    return await get_session_logs_impl(ctx, input)
