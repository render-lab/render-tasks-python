from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_REVIEW_RETRY
from .types import AwaitReviewInput, ReviewProgressDTO


async def await_review_impl(
    ctx: TaskContext, input: AwaitReviewInput, *, deps: Deps | None = None
) -> ReviewProgressDTO:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.await_review(input)


@app.task(name="langsmith.awaitReview", retry=LANGSMITH_REVIEW_RETRY)
async def await_review(ctx: TaskContext, input: AwaitReviewInput) -> ReviewProgressDTO:
    return await await_review_impl(ctx, input)
