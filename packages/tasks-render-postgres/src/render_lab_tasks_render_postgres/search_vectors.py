from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PG_RETRY
from .types import SearchVectorsInput, SearchVectorsResult


async def search_vectors_impl(
    ctx: TaskContext, input: SearchVectorsInput, *, deps: Deps | None = None
) -> SearchVectorsResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_postgres.search_vectors(input)


@app.task(name="postgres.searchVectors", retry=PG_RETRY)
async def search_vectors(ctx: TaskContext, input: SearchVectorsInput) -> SearchVectorsResult:
    return await search_vectors_impl(ctx, input)
