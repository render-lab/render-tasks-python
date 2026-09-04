from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import CancelStatementInput, CancelStatementResult


async def cancel_statement_impl(
    ctx: TaskContext, input: CancelStatementInput, *, deps: Deps | None = None
) -> CancelStatementResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.cancel_statement(input)


@app.task(name="snowflake.cancelStatement", retry=SNOWFLAKE_REQUEST_RETRY)
async def cancel_statement(ctx: TaskContext, input: CancelStatementInput) -> CancelStatementResult:
    return await cancel_statement_impl(ctx, input)
