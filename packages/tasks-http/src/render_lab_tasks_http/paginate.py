from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HTTP_RETRY
from .types import PaginateInput, PaginateResult


async def paginate_impl(
    ctx: TaskContext, input: PaginateInput, *, deps: Deps | None = None
) -> PaginateResult:
    async with dependencies(deps) as resolved:
        return await resolved.http.paginate(input)


@app.task(name="http.paginate", retry=HTTP_RETRY)
async def paginate(ctx: TaskContext, input: PaginateInput) -> PaginateResult:
    return await paginate_impl(ctx, input)
