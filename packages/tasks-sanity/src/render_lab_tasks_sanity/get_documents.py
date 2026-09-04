from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import GetDocumentsInput, GetDocumentsResult


async def get_documents_impl(
    ctx: TaskContext, input: GetDocumentsInput, *, deps: Deps | None = None
) -> GetDocumentsResult:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.get_documents(input)


@app.task(name="sanity.getDocuments", retry=SANITY_RETRY)
async def get_documents(ctx: TaskContext, input: GetDocumentsInput) -> GetDocumentsResult:
    return await get_documents_impl(ctx, input)
