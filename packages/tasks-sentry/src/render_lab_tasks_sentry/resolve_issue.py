from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import ResolveIssueInput, ResolveResult


async def resolve_issue_impl(
    ctx: TaskContext, input: ResolveIssueInput, *, deps: Deps | None = None
) -> ResolveResult:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.resolve_issue(input)


@app.task(name="sentry.resolveIssue", retry=SENTRY_RETRY)
async def resolve_issue(ctx: TaskContext, input: ResolveIssueInput) -> ResolveResult:
    return await resolve_issue_impl(ctx, input)
