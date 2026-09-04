from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_READ_RETRY
from .types import GetFileInput, GetFileResult


async def get_file_impl(
    ctx: TaskContext, input: GetFileInput, *, deps: Deps | None = None
) -> GetFileResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.get_file(input)


@app.task(name="replicate.getFile", retry=REPLICATE_READ_RETRY)
async def get_file(ctx: TaskContext, input: GetFileInput) -> GetFileResult:
    return await get_file_impl(ctx, input)
