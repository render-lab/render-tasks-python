from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_RETRY
from .types import GetJobResultsInput, JobResultsPage


async def get_job_results_impl(
    ctx: TaskContext, input: GetJobResultsInput, *, deps: Deps | None = None
) -> JobResultsPage:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.get_job_results(input)


@app.task(name="firecrawl.getJobResults", retry=FIRECRAWL_RETRY)
async def get_job_results(ctx: TaskContext, input: GetJobResultsInput) -> JobResultsPage:
    return await get_job_results_impl(ctx, input)
