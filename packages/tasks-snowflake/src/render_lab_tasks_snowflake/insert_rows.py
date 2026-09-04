from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import InsertRowsInput, InsertRowsResult


async def insert_rows_impl(
    ctx: TaskContext, input: InsertRowsInput, *, deps: Deps | None = None
) -> InsertRowsResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.insert_rows(input)


@app.task(name="snowflake.insertRows", retry=SNOWFLAKE_REQUEST_RETRY)
async def insert_rows(ctx: TaskContext, input: InsertRowsInput) -> InsertRowsResult:
    return await insert_rows_impl(ctx, input)
