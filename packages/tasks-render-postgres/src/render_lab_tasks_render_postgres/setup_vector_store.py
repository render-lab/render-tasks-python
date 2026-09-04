from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PG_RETRY
from .types import SetupVectorStoreInput, SetupVectorStoreResult


async def setup_vector_store_impl(
    ctx: TaskContext, input: SetupVectorStoreInput, *, deps: Deps | None = None
) -> SetupVectorStoreResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_postgres.setup_vector_store(input)


@app.task(name="postgres.setupVectorStore", retry=PG_RETRY)
async def setup_vector_store(
    ctx: TaskContext, input: SetupVectorStoreInput
) -> SetupVectorStoreResult:
    return await setup_vector_store_impl(ctx, input)
