from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import CreateNamespaceInput, NamespaceDTO


async def create_namespace_impl(
    ctx: TaskContext, input: CreateNamespaceInput, *, deps: Deps | None = None
) -> NamespaceDTO:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.create_namespace(input)


@app.task(name="pinecone.createNamespace", retry=PINECONE_RETRY)
async def create_namespace(ctx: TaskContext, input: CreateNamespaceInput) -> NamespaceDTO:
    return await create_namespace_impl(ctx, input)
