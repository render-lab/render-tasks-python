from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import DeleteDocumentInput, DeleteResult


async def delete_document_impl(
    ctx: TaskContext, input: DeleteDocumentInput, *, deps: Deps | None = None
) -> DeleteResult:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.delete_document(input)


@app.task(name="sanity.deleteDocument", retry=SANITY_RETRY)
async def delete_document(ctx: TaskContext, input: DeleteDocumentInput) -> DeleteResult:
    return await delete_document_impl(ctx, input)
