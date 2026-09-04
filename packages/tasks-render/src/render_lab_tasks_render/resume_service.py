from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import ResumeServiceInput, ResumeServiceResult


async def resume_service_impl(
    ctx: TaskContext, input: ResumeServiceInput, *, deps: Deps | None = None
) -> ResumeServiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.resume_service(input)


@app.task(name="render.resumeService", retry=RENDER_RETRY)
async def resume_service(ctx: TaskContext, input: ResumeServiceInput) -> ResumeServiceResult:
    return await resume_service_impl(ctx, input)
