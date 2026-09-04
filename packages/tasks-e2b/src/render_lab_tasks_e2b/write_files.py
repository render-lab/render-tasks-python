from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import WriteFilesInput, WriteFilesResult


async def write_files_impl(
    ctx: TaskContext, input: WriteFilesInput, *, deps: Deps | None = None
) -> WriteFilesResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.write_files(input)


@app.task(name="e2b.writeFiles", retry=NO_RETRY)
async def write_files(ctx: TaskContext, input: WriteFilesInput) -> WriteFilesResult:
    return await write_files_impl(ctx, input)
