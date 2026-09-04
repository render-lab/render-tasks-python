from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import SuggestTimeInput, SuggestTimeResult


async def suggest_time_impl(
    ctx: TaskContext, input: SuggestTimeInput, *, deps: Deps | None = None
) -> SuggestTimeResult:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.suggest_time(input)


@app.task(name="gcal.suggestTime", retry=GCAL_RETRY)
async def suggest_time(ctx: TaskContext, input: SuggestTimeInput) -> SuggestTimeResult:
    return await suggest_time_impl(ctx, input)
