from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import UpdateRepositoryInput, UpdateRepositoryResult


async def update_repository_impl(
    ctx: TaskContext, input: UpdateRepositoryInput, *, deps: GitHubDeps | None = None
) -> UpdateRepositoryResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.update_repository(input)


@app.task(name="github.updateRepository", retry=GITHUB_RETRY)
async def update_repository(
    ctx: TaskContext, input: UpdateRepositoryInput
) -> UpdateRepositoryResult:
    return await update_repository_impl(ctx, input)
