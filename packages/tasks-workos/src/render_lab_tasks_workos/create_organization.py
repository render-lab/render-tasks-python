from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_NO_RETRY
from .types import CreateOrganizationInput, OrganizationDTO


async def create_organization_impl(
    ctx: TaskContext, input: CreateOrganizationInput, *, deps: Deps | None = None
) -> OrganizationDTO:
    async with dependencies(deps) as resolved:
        return await resolved.workos.create_organization(input)


@app.task(name="workos.createOrganization", retry=WORKOS_NO_RETRY)
async def create_organization(ctx: TaskContext, input: CreateOrganizationInput) -> OrganizationDTO:
    return await create_organization_impl(ctx, input)
