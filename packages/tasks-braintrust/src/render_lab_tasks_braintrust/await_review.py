from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_REVIEW_RETRY
from .types import AwaitReviewInput, ReviewProgressDTO


async def await_review_impl(
    ctx: TaskContext, input: AwaitReviewInput, *, deps: Deps | None = None
) -> ReviewProgressDTO:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.await_review(input)


@app.task(name="braintrust.awaitReview", retry=BRAINTRUST_REVIEW_RETRY)
async def await_review(ctx: TaskContext, input: AwaitReviewInput) -> ReviewProgressDTO:
    return await await_review_impl(ctx, input)
