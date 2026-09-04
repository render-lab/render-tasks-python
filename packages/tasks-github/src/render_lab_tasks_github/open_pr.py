from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import OpenPRInput, PullRequestDTO


async def open_pr_impl(
    ctx: TaskContext, input: OpenPRInput, *, deps: GitHubDeps | None = None
) -> PullRequestDTO:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.open_pr(input)


@app.task(name="github.openPR", retry=GITHUB_RETRY)
async def open_pr(ctx: TaskContext, input: OpenPRInput) -> PullRequestDTO:
    return await open_pr_impl(ctx, input)
