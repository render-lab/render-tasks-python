from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_READ_RETRY
from .types import DeleteFileInput, DeleteFileResult


async def delete_file_impl(
    ctx: TaskContext, input: DeleteFileInput, *, deps: Deps | None = None
) -> DeleteFileResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.delete_file(input)


@app.task(name="replicate.deleteFile", retry=REPLICATE_READ_RETRY)
async def delete_file(ctx: TaskContext, input: DeleteFileInput) -> DeleteFileResult:
    return await delete_file_impl(ctx, input)
