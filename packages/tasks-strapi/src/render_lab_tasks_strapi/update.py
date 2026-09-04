from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_RETRY
from .types import UpdateInput, WriteResult


async def update_impl(
    ctx: TaskContext, input: UpdateInput, *, deps: Deps | None = None
) -> WriteResult:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.update(input)


@app.task(name="strapi.update", retry=STRAPI_RETRY)
async def update(ctx: TaskContext, input: UpdateInput) -> WriteResult:
    return await update_impl(ctx, input)
