from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SNOWFLAKE_AWAIT_RETRY
from .types import AwaitStatementInput, StatementStatusResult


async def await_statement_impl(
    ctx: TaskContext, input: AwaitStatementInput, *, deps: Deps | None = None
) -> StatementStatusResult:
    async with dependencies(deps) as resolved:
        return await resolved.snowflake.await_statement(input)


@app.task(name="snowflake.awaitStatement", retry=SNOWFLAKE_AWAIT_RETRY)
async def await_statement(ctx: TaskContext, input: AwaitStatementInput) -> StatementStatusResult:
    return await await_statement_impl(ctx, input)
