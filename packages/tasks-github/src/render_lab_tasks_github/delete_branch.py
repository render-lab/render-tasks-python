from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import DeleteBranchInput, DeleteBranchResult


async def delete_branch_impl(
    ctx: TaskContext, input: DeleteBranchInput, *, deps: GitHubDeps | None = None
) -> DeleteBranchResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.delete_branch(input)


@app.task(name="github.deleteBranch", retry=GITHUB_RETRY)
async def delete_branch(ctx: TaskContext, input: DeleteBranchInput) -> DeleteBranchResult:
    return await delete_branch_impl(ctx, input)
