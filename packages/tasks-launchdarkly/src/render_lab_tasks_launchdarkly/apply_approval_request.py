from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_NO_RETRY
from .types import ApplyApprovalRequestInput, ApplyApprovalRequestResult


async def apply_approval_request_impl(
    ctx: TaskContext, input: ApplyApprovalRequestInput, *, deps: Deps | None = None
) -> ApplyApprovalRequestResult:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.apply_approval_request(input)


@app.task(name="launchdarkly.applyApprovalRequest", retry=LAUNCHDARKLY_NO_RETRY)
async def apply_approval_request(
    ctx: TaskContext, input: ApplyApprovalRequestInput
) -> ApplyApprovalRequestResult:
    return await apply_approval_request_impl(ctx, input)
