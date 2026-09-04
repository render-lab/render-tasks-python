from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import IgnoreIssueInput, SentryIssue


async def ignore_issue_impl(
    ctx: TaskContext, input: IgnoreIssueInput, *, deps: Deps | None = None
) -> SentryIssue:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.ignore_issue(input)


@app.task(name="sentry.ignoreIssue", retry=SENTRY_RETRY)
async def ignore_issue(ctx: TaskContext, input: IgnoreIssueInput) -> SentryIssue:
    return await ignore_issue_impl(ctx, input)
