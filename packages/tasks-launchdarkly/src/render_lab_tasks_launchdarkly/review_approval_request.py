from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_NO_RETRY
from .types import ApprovalRequestDTO, ReviewApprovalRequestInput


async def review_approval_request_impl(
    ctx: TaskContext, input: ReviewApprovalRequestInput, *, deps: Deps | None = None
) -> ApprovalRequestDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.review_approval_request(input)


@app.task(name="launchdarkly.reviewApprovalRequest", retry=LAUNCHDARKLY_NO_RETRY)
async def review_approval_request(
    ctx: TaskContext, input: ReviewApprovalRequestInput
) -> ApprovalRequestDTO:
    return await review_approval_request_impl(ctx, input)
