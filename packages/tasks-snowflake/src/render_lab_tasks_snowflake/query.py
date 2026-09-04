from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import QueryInput, StatementResult


async def query_impl(
    ctx: TaskContext, input: QueryInput, *, deps: Deps | None = None
) -> StatementResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.query(input)


@app.task(name="snowflake.query", retry=SNOWFLAKE_REQUEST_RETRY)
async def query(ctx: TaskContext, input: QueryInput) -> StatementResult:
    return await query_impl(ctx, input)
