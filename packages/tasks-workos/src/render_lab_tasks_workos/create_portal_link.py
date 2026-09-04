from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_NO_RETRY
from .types import CreatePortalLinkInput, PortalLinkDTO


async def create_portal_link_impl(
    ctx: TaskContext, input: CreatePortalLinkInput, *, deps: Deps | None = None
) -> PortalLinkDTO:
    async with dependencies(deps) as resolved:
        return await resolved.workos.create_portal_link(input)


@app.task(name="workos.createPortalLink", retry=WORKOS_NO_RETRY)
async def create_portal_link(ctx: TaskContext, input: CreatePortalLinkInput) -> PortalLinkDTO:
    return await create_portal_link_impl(ctx, input)
