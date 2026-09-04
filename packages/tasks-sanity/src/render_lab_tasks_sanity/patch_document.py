from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import PatchDocumentInput, SanityDocument


async def patch_document_impl(
    ctx: TaskContext, input: PatchDocumentInput, *, deps: Deps | None = None
) -> SanityDocument:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.patch_document(input)


@app.task(name="sanity.patchDocument", retry=SANITY_RETRY)
async def patch_document(ctx: TaskContext, input: PatchDocumentInput) -> SanityDocument:
    return await patch_document_impl(ctx, input)
