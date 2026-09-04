from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_NO_RETRY
from .types import CreateInput, WriteResult


async def create_impl(
    ctx: TaskContext, input: CreateInput, *, deps: Deps | None = None
) -> WriteResult:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.create(input)


@app.task(name="strapi.create", retry=STRAPI_NO_RETRY)
async def create(ctx: TaskContext, input: CreateInput) -> WriteResult:
    return await create_impl(ctx, input)
