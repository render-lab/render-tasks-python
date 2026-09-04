from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import GetPRInput, PullRequestDetailDTO


async def get_pr_impl(
    ctx: TaskContext, input: GetPRInput, *, deps: GitHubDeps | None = None
) -> PullRequestDetailDTO:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.get_pr(input)


@app.task(name="github.getPR", retry=GITHUB_RETRY)
async def get_pr(ctx: TaskContext, input: GetPRInput) -> PullRequestDetailDTO:
    return await get_pr_impl(ctx, input)
