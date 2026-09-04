from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_NO_RETRY
from .types import ApprovalRequestDTO, CreateApprovalRequestInput


async def create_approval_request_impl(
    ctx: TaskContext, input: CreateApprovalRequestInput, *, deps: Deps | None = None
) -> ApprovalRequestDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.create_approval_request(input)


@app.task(name="launchdarkly.createApprovalRequest", retry=LAUNCHDARKLY_NO_RETRY)
async def create_approval_request(
    ctx: TaskContext, input: CreateApprovalRequestInput
) -> ApprovalRequestDTO:
    return await create_approval_request_impl(ctx, input)
