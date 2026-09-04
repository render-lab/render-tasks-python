from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import ReadFileInput, ReadFileResult


async def read_file_impl(
    ctx: TaskContext, input: ReadFileInput, *, deps: Deps | None = None
) -> ReadFileResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.read_file(input)


@app.task(name="e2b.readFile", retry=NO_RETRY)
async def read_file(ctx: TaskContext, input: ReadFileInput) -> ReadFileResult:
    return await read_file_impl(ctx, input)
