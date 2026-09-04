from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import AssignIssueInput, AssignResult


async def assign_issue_impl(
    ctx: TaskContext, input: AssignIssueInput, *, deps: Deps | None = None
) -> AssignResult:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.assign_issue(input)


@app.task(name="sentry.assignIssue", retry=SENTRY_RETRY)
async def assign_issue(ctx: TaskContext, input: AssignIssueInput) -> AssignResult:
    return await assign_issue_impl(ctx, input)
