from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import UpsertVectorsInput, UpsertVectorsResult


async def upsert_vectors_impl(
    ctx: TaskContext, input: UpsertVectorsInput, *, deps: Deps | None = None
) -> UpsertVectorsResult:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.upsert_vectors(input)


@app.task(name="pinecone.upsertVectors", retry=PINECONE_RETRY)
async def upsert_vectors(ctx: TaskContext, input: UpsertVectorsInput) -> UpsertVectorsResult:
    return await upsert_vectors_impl(ctx, input)
