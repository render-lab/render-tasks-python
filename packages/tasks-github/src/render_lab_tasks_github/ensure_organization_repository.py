from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import EnsureOrganizationRepositoryInput, EnsureOrganizationRepositoryResult


async def ensure_organization_repository_impl(
    ctx: TaskContext, input: EnsureOrganizationRepositoryInput, *, deps: GitHubDeps | None = None
) -> EnsureOrganizationRepositoryResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.ensure_organization_repository(input)


@app.task(name="github.ensureOrganizationRepository", retry=GITHUB_RETRY)
async def ensure_organization_repository(
    ctx: TaskContext, input: EnsureOrganizationRepositoryInput
) -> EnsureOrganizationRepositoryResult:
    return await ensure_organization_repository_impl(ctx, input)
