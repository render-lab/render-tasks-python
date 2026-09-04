from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import ListOnCallInput, OnCall


async def list_on_call_impl(
    ctx: TaskContext, input: ListOnCallInput, *, deps: Deps | None = None
) -> list[OnCall]:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.list_on_call(input)


@app.task(name="pagerduty.listOnCall", retry=PD_RETRY)
async def list_on_call(ctx: TaskContext, input: ListOnCallInput) -> list[OnCall]:
    return await list_on_call_impl(ctx, input)
