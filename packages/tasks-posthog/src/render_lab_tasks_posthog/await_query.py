from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_QUERY_RETRY
from .types import AwaitQueryInput, QueryResultDTO


async def await_query_impl(
    ctx: TaskContext, input: AwaitQueryInput, *, deps: Deps | None = None
) -> QueryResultDTO:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.await_query(input)


@app.task(name="posthog.awaitQuery", retry=POSTHOG_QUERY_RETRY)
async def await_query(ctx: TaskContext, input: AwaitQueryInput) -> QueryResultDTO:
    return await await_query_impl(ctx, input)
