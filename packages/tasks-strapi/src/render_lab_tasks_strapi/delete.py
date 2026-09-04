from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_RETRY
from .types import DeleteInput, DeleteResult


async def delete_impl(
    ctx: TaskContext, input: DeleteInput, *, deps: Deps | None = None
) -> DeleteResult:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.delete(input)


@app.task(name="strapi.delete", retry=STRAPI_RETRY)
async def delete(ctx: TaskContext, input: DeleteInput) -> DeleteResult:
    return await delete_impl(ctx, input)
