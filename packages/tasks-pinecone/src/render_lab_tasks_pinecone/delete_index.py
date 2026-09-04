from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import DeleteIndexInput, DeleteIndexResult


async def delete_index_impl(
    ctx: TaskContext, input: DeleteIndexInput, *, deps: Deps | None = None
) -> DeleteIndexResult:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.delete_index(input)


@app.task(name="pinecone.deleteIndex", retry=PINECONE_RETRY)
async def delete_index(ctx: TaskContext, input: DeleteIndexInput) -> DeleteIndexResult:
    return await delete_index_impl(ctx, input)
