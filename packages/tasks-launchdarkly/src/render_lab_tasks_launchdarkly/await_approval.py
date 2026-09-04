from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_APPROVAL_RETRY
from .types import AwaitApprovalInput, AwaitApprovalResult


async def await_approval_impl(
    ctx: TaskContext, input: AwaitApprovalInput, *, deps: Deps | None = None
) -> AwaitApprovalResult:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.await_approval(input)


@app.task(name="launchdarkly.awaitApproval", retry=LAUNCHDARKLY_APPROVAL_RETRY)
async def await_approval(ctx: TaskContext, input: AwaitApprovalInput) -> AwaitApprovalResult:
    return await await_approval_impl(ctx, input)
