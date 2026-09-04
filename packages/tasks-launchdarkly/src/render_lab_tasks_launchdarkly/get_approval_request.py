from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_RETRY
from .types import ApprovalRequestDTO, GetApprovalRequestInput


async def get_approval_request_impl(
    ctx: TaskContext, input: GetApprovalRequestInput, *, deps: Deps | None = None
) -> ApprovalRequestDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.get_approval_request(input)


@app.task(name="launchdarkly.getApprovalRequest", retry=LAUNCHDARKLY_RETRY)
async def get_approval_request(
    ctx: TaskContext, input: GetApprovalRequestInput
) -> ApprovalRequestDTO:
    return await get_approval_request_impl(ctx, input)
