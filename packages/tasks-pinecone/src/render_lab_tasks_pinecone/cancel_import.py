from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_RETRY
from .types import CancelImportInput, CancelImportResult


async def cancel_import_impl(
    ctx: TaskContext, input: CancelImportInput, *, deps: Deps | None = None
) -> CancelImportResult:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.cancel_import(input)


@app.task(name="pinecone.cancelImport", retry=PINECONE_RETRY)
async def cancel_import(ctx: TaskContext, input: CancelImportInput) -> CancelImportResult:
    return await cancel_import_impl(ctx, input)
