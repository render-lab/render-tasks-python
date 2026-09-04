from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import UpdateDealInput, UpdateDealResult


async def update_deal_impl(
    ctx: TaskContext, input: UpdateDealInput, *, deps: Deps | None = None
) -> UpdateDealResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.update_deal(input)


@app.task(name="hubspot.updateDeal", retry=HUBSPOT_RETRY)
async def update_deal(ctx: TaskContext, input: UpdateDealInput) -> UpdateDealResult:
    return await update_deal_impl(ctx, input)
