from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import GetReviewProgressInput, ReviewProgressDTO


async def get_review_progress_impl(
    ctx: TaskContext, input: GetReviewProgressInput, *, deps: Deps | None = None
) -> ReviewProgressDTO:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.get_review_progress(input)


@app.task(name="braintrust.getReviewProgress", retry=BRAINTRUST_RETRY)
async def get_review_progress(ctx: TaskContext, input: GetReviewProgressInput) -> ReviewProgressDTO:
    return await get_review_progress_impl(ctx, input)
