from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import ReviewPRInput, ReviewResult


async def review_pr_impl(
    ctx: TaskContext, input: ReviewPRInput, *, deps: GitHubDeps | None = None
) -> ReviewResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.review_pr(input)


@app.task(name="github.reviewPR", retry=GITHUB_RETRY)
async def review_pr(ctx: TaskContext, input: ReviewPRInput) -> ReviewResult:
    return await review_pr_impl(ctx, input)
