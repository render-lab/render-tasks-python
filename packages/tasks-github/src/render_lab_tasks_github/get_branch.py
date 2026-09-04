from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import GetBranchInput, GetBranchResult


async def get_branch_impl(
    ctx: TaskContext, input: GetBranchInput, *, deps: GitHubDeps | None = None
) -> GetBranchResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.get_branch(input)


@app.task(name="github.getBranch", retry=GITHUB_RETRY)
async def get_branch(ctx: TaskContext, input: GetBranchInput) -> GetBranchResult:
    return await get_branch_impl(ctx, input)
