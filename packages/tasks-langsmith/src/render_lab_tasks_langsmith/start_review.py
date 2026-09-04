from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import StartReviewInput, StartReviewResult


async def start_review_impl(
    ctx: TaskContext, input: StartReviewInput, *, deps: Deps | None = None
) -> StartReviewResult:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.start_review(input)


@app.task(name="langsmith.startReview", retry=LANGSMITH_RETRY)
async def start_review(ctx: TaskContext, input: StartReviewInput) -> StartReviewResult:
    return await start_review_impl(ctx, input)
