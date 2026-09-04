from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import ExecuteManyInput, ExecuteManyResult


async def execute_many_impl(
    ctx: TaskContext, input: ExecuteManyInput, *, deps: Deps | None = None
) -> ExecuteManyResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.execute_many(input)


@app.task(name="snowflake.executeMany", retry=SNOWFLAKE_REQUEST_RETRY)
async def execute_many(ctx: TaskContext, input: ExecuteManyInput) -> ExecuteManyResult:
    return await execute_many_impl(ctx, input)
