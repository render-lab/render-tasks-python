from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PG_RETRY
from .types import TransactionInput, TransactionResult


async def transaction_impl(
    ctx: TaskContext, input: TransactionInput, *, deps: Deps | None = None
) -> TransactionResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_postgres.transaction(input)


@app.task(name="postgres.transaction", retry=PG_RETRY)
async def transaction(ctx: TaskContext, input: TransactionInput) -> TransactionResult:
    return await transaction_impl(ctx, input)
