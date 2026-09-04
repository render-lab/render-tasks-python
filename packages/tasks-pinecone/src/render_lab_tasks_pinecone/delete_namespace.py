from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import DeleteNamespaceInput, DeleteNamespaceResult


async def delete_namespace_impl(
    ctx: TaskContext, input: DeleteNamespaceInput, *, deps: Deps | None = None
) -> DeleteNamespaceResult:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.delete_namespace(input)


@app.task(name="pinecone.deleteNamespace", retry=PINECONE_RETRY)
async def delete_namespace(ctx: TaskContext, input: DeleteNamespaceInput) -> DeleteNamespaceResult:
    return await delete_namespace_impl(ctx, input)
