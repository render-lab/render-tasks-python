from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import TemplateInput, TemplateResult


async def template_impl(
    ctx: TaskContext, input: TemplateInput, *, deps: Deps | None = None
) -> TemplateResult:
    async with dependencies(deps) as resolved:
        return await resolved.resend.template(input)


@app.task(name="resend.template", retry=NO_RETRY)
async def template(ctx: TaskContext, input: TemplateInput) -> TemplateResult:
    return await template_impl(ctx, input)
