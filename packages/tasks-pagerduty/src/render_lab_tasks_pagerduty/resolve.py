from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import EventResult, ResolveInput


async def resolve_impl(
    ctx: TaskContext, input: ResolveInput, *, deps: Deps | None = None
) -> EventResult:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.resolve(input)


@app.task(name="pagerduty.resolve", retry=PD_RETRY)
async def resolve(ctx: TaskContext, input: ResolveInput) -> EventResult:
    return await resolve_impl(ctx, input)
