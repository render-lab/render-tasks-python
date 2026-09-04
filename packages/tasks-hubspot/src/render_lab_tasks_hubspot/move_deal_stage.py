from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import MoveDealStageInput, MoveDealStageResult


async def move_deal_stage_impl(
    ctx: TaskContext, input: MoveDealStageInput, *, deps: Deps | None = None
) -> MoveDealStageResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.move_deal_stage(input)


@app.task(name="hubspot.moveDealStage", retry=HUBSPOT_RETRY)
async def move_deal_stage(ctx: TaskContext, input: MoveDealStageInput) -> MoveDealStageResult:
    return await move_deal_stage_impl(ctx, input)
