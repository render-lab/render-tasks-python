from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import GetRepositoryInput, GetRepositoryResult


async def get_repository_impl(
    ctx: TaskContext, input: GetRepositoryInput, *, deps: GitHubDeps | None = None
) -> GetRepositoryResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.get_repository(input)


@app.task(name="github.getRepository", retry=GITHUB_RETRY)
async def get_repository(ctx: TaskContext, input: GetRepositoryInput) -> GetRepositoryResult:
    return await get_repository_impl(ctx, input)
