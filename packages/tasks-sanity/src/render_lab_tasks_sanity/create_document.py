from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import CreateDocumentInput, SanityDocument


async def create_document_impl(
    ctx: TaskContext, input: CreateDocumentInput, *, deps: Deps | None = None
) -> SanityDocument:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.create_document(input)


@app.task(name="sanity.createDocument", retry=SANITY_RETRY)
async def create_document(ctx: TaskContext, input: CreateDocumentInput) -> SanityDocument:
    return await create_document_impl(ctx, input)
