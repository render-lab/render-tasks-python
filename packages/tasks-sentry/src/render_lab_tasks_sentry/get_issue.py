from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import GetIssueInput, SentryIssue


async def get_issue_impl(
    ctx: TaskContext, input: GetIssueInput, *, deps: Deps | None = None
) -> SentryIssue:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.get_issue(input)


@app.task(name="sentry.getIssue", retry=SENTRY_RETRY)
async def get_issue(ctx: TaskContext, input: GetIssueInput) -> SentryIssue:
    return await get_issue_impl(ctx, input)
