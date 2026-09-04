from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import QueryRunDTO, RunQueryInput


async def run_query_impl(
    ctx: TaskContext, input: RunQueryInput, *, deps: Deps | None = None
) -> QueryRunDTO:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.run_query(input)


@app.task(name="posthog.runQuery", retry=POSTHOG_NO_RETRY)
async def run_query(ctx: TaskContext, input: RunQueryInput) -> QueryRunDTO:
    return await run_query_impl(ctx, input)
