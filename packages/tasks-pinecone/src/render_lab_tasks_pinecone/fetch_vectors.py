from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import FetchVectorsInput, FetchVectorsResult


async def fetch_vectors_impl(
    ctx: TaskContext, input: FetchVectorsInput, *, deps: Deps | None = None
) -> FetchVectorsResult:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.fetch_vectors(input)


@app.task(name="pinecone.fetchVectors", retry=PINECONE_RETRY)
async def fetch_vectors(ctx: TaskContext, input: FetchVectorsInput) -> FetchVectorsResult:
    return await fetch_vectors_impl(ctx, input)
