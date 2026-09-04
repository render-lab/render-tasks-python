from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import RevokeInvitationInput, RevokeInvitationResult


async def revoke_invitation_impl(
    ctx: TaskContext, input: RevokeInvitationInput, *, deps: Deps | None = None
) -> RevokeInvitationResult:
    async with dependencies(deps) as resolved:
        return await resolved.workos.revoke_invitation(input)


@app.task(name="workos.revokeInvitation", retry=WORKOS_RETRY)
async def revoke_invitation(
    ctx: TaskContext, input: RevokeInvitationInput
) -> RevokeInvitationResult:
    return await revoke_invitation_impl(ctx, input)
