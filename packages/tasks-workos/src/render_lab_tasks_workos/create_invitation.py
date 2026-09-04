from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_NO_RETRY
from .types import CreateInvitationInput, InvitationDTO


async def create_invitation_impl(
    ctx: TaskContext, input: CreateInvitationInput, *, deps: Deps | None = None
) -> InvitationDTO:
    async with dependencies(deps) as resolved:
        return await resolved.workos.create_invitation(input)


@app.task(name="workos.createInvitation", retry=WORKOS_NO_RETRY)
async def create_invitation(ctx: TaskContext, input: CreateInvitationInput) -> InvitationDTO:
    return await create_invitation_impl(ctx, input)
