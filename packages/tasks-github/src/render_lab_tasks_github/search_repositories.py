from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import RepositoryDTO, SearchRepositoriesInput


async def search_repositories_impl(
    ctx: TaskContext, input: SearchRepositoriesInput, *, deps: GitHubDeps | None = None
) -> list[RepositoryDTO]:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.search_repositories(input)


@app.task(name="github.searchRepositories", retry=GITHUB_RETRY)
async def search_repositories(
    ctx: TaskContext, input: SearchRepositoriesInput
) -> list[RepositoryDTO]:
    return await search_repositories_impl(ctx, input)
