from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_RETRY
from .types import FindInput, FindResult


async def find_impl(ctx: TaskContext, input: FindInput, *, deps: Deps | None = None) -> FindResult:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.find(input)


@app.task(name="strapi.find", retry=STRAPI_RETRY)
async def find(ctx: TaskContext, input: FindInput) -> FindResult:
    return await find_impl(ctx, input)
