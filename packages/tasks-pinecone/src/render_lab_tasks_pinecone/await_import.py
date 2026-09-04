from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_IMPORT_RETRY
from .types import AwaitImportInput, ImportDTO


async def await_import_impl(
    ctx: TaskContext, input: AwaitImportInput, *, deps: Deps | None = None
) -> ImportDTO:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.await_import(input)


@app.task(name="pinecone.awaitImport", retry=PINECONE_IMPORT_RETRY)
async def await_import(ctx: TaskContext, input: AwaitImportInput) -> ImportDTO:
    return await await_import_impl(ctx, input)
