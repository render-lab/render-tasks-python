from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import ListNewErrorsInput, SentryIssue


async def list_new_errors_impl(
    ctx: TaskContext, input: ListNewErrorsInput, *, deps: Deps | None = None
) -> list[SentryIssue]:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.list_new_errors(input)


@app.task(name="sentry.listNewErrors", retry=SENTRY_RETRY)
async def list_new_errors(ctx: TaskContext, input: ListNewErrorsInput) -> list[SentryIssue]:
    return await list_new_errors_impl(ctx, input)
