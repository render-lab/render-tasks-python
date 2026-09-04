from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import GetDocumentInput, SanityDocument


async def get_document_impl(
    ctx: TaskContext, input: GetDocumentInput, *, deps: Deps | None = None
) -> SanityDocument | None:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.get_document(input)


@app.task(name="sanity.getDocument", retry=SANITY_RETRY)
async def get_document(ctx: TaskContext, input: GetDocumentInput) -> SanityDocument | None:
    return await get_document_impl(ctx, input)
