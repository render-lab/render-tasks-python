from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_RETRY
from .types import FindOneInput, FindOneResult


async def find_one_impl(
    ctx: TaskContext, input: FindOneInput, *, deps: Deps | None = None
) -> FindOneResult:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.find_one(input)


@app.task(name="strapi.findOne", retry=STRAPI_RETRY)
async def find_one(ctx: TaskContext, input: FindOneInput) -> FindOneResult:
    return await find_one_impl(ctx, input)
