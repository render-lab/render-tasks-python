from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import CreateBranchInput, CreateBranchResult


async def create_branch_impl(
    ctx: TaskContext, input: CreateBranchInput, *, deps: GitHubDeps | None = None
) -> CreateBranchResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.create_branch(input)


@app.task(name="github.createBranch", retry=GITHUB_RETRY)
async def create_branch(ctx: TaskContext, input: CreateBranchInput) -> CreateBranchResult:
    return await create_branch_impl(ctx, input)
