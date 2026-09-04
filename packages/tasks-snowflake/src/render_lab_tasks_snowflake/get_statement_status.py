from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import GetStatementStatusInput, StatementStatusResult


async def get_statement_status_impl(
    ctx: TaskContext, input: GetStatementStatusInput, *, deps: Deps | None = None
) -> StatementStatusResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.get_statement_status(input)


@app.task(name="snowflake.getStatementStatus", retry=SNOWFLAKE_REQUEST_RETRY)
async def get_statement_status(
    ctx: TaskContext, input: GetStatementStatusInput
) -> StatementStatusResult:
    return await get_statement_status_impl(ctx, input)
