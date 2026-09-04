from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import ListOrganizationRepositoriesInput, ListOrganizationRepositoriesResult


async def list_organization_repositories_impl(
    ctx: TaskContext, input: ListOrganizationRepositoriesInput, *, deps: GitHubDeps | None = None
) -> ListOrganizationRepositoriesResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.list_organization_repositories(input)


@app.task(name="github.listOrganizationRepositories", retry=GITHUB_RETRY)
async def list_organization_repositories(
    ctx: TaskContext, input: ListOrganizationRepositoriesInput
) -> ListOrganizationRepositoriesResult:
    return await list_organization_repositories_impl(ctx, input)
