from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_NO_RETRY
from .types import ImportDTO, StartImportInput


async def start_import_impl(
    ctx: TaskContext, input: StartImportInput, *, deps: Deps | None = None
) -> ImportDTO:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.start_import(input)


@app.task(name="pinecone.startImport", retry=PINECONE_NO_RETRY)
async def start_import(ctx: TaskContext, input: StartImportInput) -> ImportDTO:
    return await start_import_impl(ctx, input)
