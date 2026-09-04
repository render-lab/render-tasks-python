from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_AWAIT_RETRY
from .types import AwaitJobInput, ZendeskJob


async def await_job_impl(
    ctx: TaskContext, input: AwaitJobInput, *, deps: Deps | None = None
) -> ZendeskJob:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.await_job(input)


@app.task(name="zendesk.awaitJob", retry=ZENDESK_AWAIT_RETRY)
async def await_job(ctx: TaskContext, input: AwaitJobInput) -> ZendeskJob:
    return await await_job_impl(ctx, input)
