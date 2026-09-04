from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import OrganizationDTO, UpdateOrganizationInput


async def update_organization_impl(
    ctx: TaskContext, input: UpdateOrganizationInput, *, deps: Deps | None = None
) -> OrganizationDTO:
    async with dependencies(deps) as resolved:
        return await resolved.workos.update_organization(input)


@app.task(name="workos.updateOrganization", retry=WORKOS_RETRY)
async def update_organization(ctx: TaskContext, input: UpdateOrganizationInput) -> OrganizationDTO:
    return await update_organization_impl(ctx, input)
