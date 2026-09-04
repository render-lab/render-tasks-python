from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import CreateDealInput, CreateDealResult


async def create_deal_impl(
    ctx: TaskContext, input: CreateDealInput, *, deps: Deps | None = None
) -> CreateDealResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.create_deal(input)


@app.task(name="hubspot.createDeal", retry=HUBSPOT_RETRY)
async def create_deal(ctx: TaskContext, input: CreateDealInput) -> CreateDealResult:
    return await create_deal_impl(ctx, input)
