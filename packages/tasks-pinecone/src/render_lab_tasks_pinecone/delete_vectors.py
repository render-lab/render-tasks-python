from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import DeleteVectorsInput, DeleteVectorsResult


async def delete_vectors_impl(
    ctx: TaskContext, input: DeleteVectorsInput, *, deps: Deps | None = None
) -> DeleteVectorsResult:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.delete_vectors(input)


@app.task(name="pinecone.deleteVectors", retry=PINECONE_RETRY)
async def delete_vectors(ctx: TaskContext, input: DeleteVectorsInput) -> DeleteVectorsResult:
    return await delete_vectors_impl(ctx, input)
