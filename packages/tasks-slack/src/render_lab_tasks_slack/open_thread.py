from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import SLACK_RETRY
from .types import OpenThreadInput, ThreadRef


async def open_thread_impl(
    ctx: TaskContext, input: OpenThreadInput, *, deps: SlackDeps | None = None
) -> ThreadRef:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).open_thread(input)


@app.task(name="slack.openThread", retry=SLACK_RETRY)
async def open_thread(ctx: TaskContext, input: OpenThreadInput) -> ThreadRef:
    return await open_thread_impl(ctx, input)
