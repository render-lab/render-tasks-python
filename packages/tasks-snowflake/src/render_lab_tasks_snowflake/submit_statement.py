from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_REQUEST_RETRY
from .types import StatementRef, SubmitStatementInput


async def submit_statement_impl(
    ctx: TaskContext, input: SubmitStatementInput, *, deps: Deps | None = None
) -> StatementRef:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.submit_statement(input)


@app.task(name="snowflake.submitStatement", retry=SNOWFLAKE_REQUEST_RETRY)
async def submit_statement(ctx: TaskContext, input: SubmitStatementInput) -> StatementRef:
    return await submit_statement_impl(ctx, input)
