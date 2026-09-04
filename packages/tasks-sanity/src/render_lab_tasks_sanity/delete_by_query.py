from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import DeleteByQueryInput, DeleteResult


async def delete_by_query_impl(
    ctx: TaskContext, input: DeleteByQueryInput, *, deps: Deps | None = None
) -> DeleteResult:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.delete_by_query(input)


@app.task(name="sanity.deleteByQuery", retry=SANITY_RETRY)
async def delete_by_query(ctx: TaskContext, input: DeleteByQueryInput) -> DeleteResult:
    return await delete_by_query_impl(ctx, input)
