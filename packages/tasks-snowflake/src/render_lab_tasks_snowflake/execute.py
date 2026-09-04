from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import ExecuteInput, ExecuteResult


async def execute_impl(
    ctx: TaskContext, input: ExecuteInput, *, deps: Deps | None = None
) -> ExecuteResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.execute(input)


@app.task(name="snowflake.execute", retry=SNOWFLAKE_REQUEST_RETRY)
async def execute(ctx: TaskContext, input: ExecuteInput) -> ExecuteResult:
    return await execute_impl(ctx, input)
