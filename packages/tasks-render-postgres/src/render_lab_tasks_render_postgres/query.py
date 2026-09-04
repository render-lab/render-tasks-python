from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PG_RETRY
from .types import QueryInput, QueryResult


async def query_impl(
    ctx: TaskContext, input: QueryInput, *, deps: Deps | None = None
) -> QueryResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_postgres.query(input)


@app.task(name="postgres.query", retry=PG_RETRY)
async def query(ctx: TaskContext, input: QueryInput) -> QueryResult:
    return await query_impl(ctx, input)
