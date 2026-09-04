from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import GetStatementResultsInput, StatementResult


async def get_statement_results_impl(
    ctx: TaskContext, input: GetStatementResultsInput, *, deps: Deps | None = None
) -> StatementResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.get_statement_results(input)


@app.task(name="snowflake.getStatementResults", retry=SNOWFLAKE_REQUEST_RETRY)
async def get_statement_results(
    ctx: TaskContext, input: GetStatementResultsInput
) -> StatementResult:
    return await get_statement_results_impl(ctx, input)
