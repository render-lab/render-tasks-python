from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import DeleteInput, DeleteResult


async def delete_impl(
    ctx: TaskContext, input: DeleteInput, *, deps: Deps | None = None
) -> DeleteResult:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.delete(input)


@app.task(name="gdrive.delete", retry=GDRIVE_RETRY)
async def delete(ctx: TaskContext, input: DeleteInput) -> DeleteResult:
    return await delete_impl(ctx, input)
