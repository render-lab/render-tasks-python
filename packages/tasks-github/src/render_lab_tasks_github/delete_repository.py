from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import DeleteRepositoryInput, DeleteRepositoryResult


async def delete_repository_impl(
    ctx: TaskContext, input: DeleteRepositoryInput, *, deps: GitHubDeps | None = None
) -> DeleteRepositoryResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.delete_repository(input)


@app.task(name="github.deleteRepository", retry=GITHUB_RETRY)
async def delete_repository(
    ctx: TaskContext, input: DeleteRepositoryInput
) -> DeleteRepositoryResult:
    return await delete_repository_impl(ctx, input)
