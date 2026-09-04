from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HTTP_RETRY
from .types import RequestInput, RequestResult


async def request_impl(
    ctx: TaskContext, input: RequestInput, *, deps: Deps | None = None
) -> RequestResult:
    async with dependencies(deps) as resolved:
        return await resolved.http.request(input)


@app.task(name="http.request", retry=HTTP_RETRY)
async def request(ctx: TaskContext, input: RequestInput) -> RequestResult:
    return await request_impl(ctx, input)
