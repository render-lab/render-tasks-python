from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import ListNamespacesInput, ListNamespacesResult


async def list_namespaces_impl(
    ctx: TaskContext, input: ListNamespacesInput, *, deps: Deps | None = None
) -> ListNamespacesResult:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.list_namespaces(input)


@app.task(name="pinecone.listNamespaces", retry=PINECONE_RETRY)
async def list_namespaces(ctx: TaskContext, input: ListNamespacesInput) -> ListNamespacesResult:
    return await list_namespaces_impl(ctx, input)
