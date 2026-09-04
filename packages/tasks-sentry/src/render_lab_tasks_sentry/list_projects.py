from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import ListProjectsInput, SentryProject


async def list_projects_impl(
    ctx: TaskContext, input: ListProjectsInput, *, deps: Deps | None = None
) -> list[SentryProject]:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.list_projects(input)


@app.task(name="sentry.listProjects", retry=SENTRY_RETRY)
async def list_projects(ctx: TaskContext, input: ListProjectsInput) -> list[SentryProject]:
    return await list_projects_impl(ctx, input)
