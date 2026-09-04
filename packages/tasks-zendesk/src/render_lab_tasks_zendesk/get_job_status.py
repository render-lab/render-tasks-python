from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_READ_RETRY
from .types import GetJobStatusInput, ZendeskJob


async def get_job_status_impl(
    ctx: TaskContext, input: GetJobStatusInput, *, deps: Deps | None = None
) -> ZendeskJob:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.get_job_status(input)


@app.task(name="zendesk.getJobStatus", retry=ZENDESK_READ_RETRY)
async def get_job_status(ctx: TaskContext, input: GetJobStatusInput) -> ZendeskJob:
    return await get_job_status_impl(ctx, input)
