from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import AddAttachmentInput, AddAttachmentResult


async def add_attachment_impl(
    ctx: TaskContext, input: AddAttachmentInput, *, deps: Deps | None = None
) -> AddAttachmentResult:
    async with dependencies(deps) as resolved:
        return await resolved.jira.add_attachment(input)


@app.task(name="jira.addAttachment", retry=JIRA_RETRY)
async def add_attachment(ctx: TaskContext, input: AddAttachmentInput) -> AddAttachmentResult:
    return await add_attachment_impl(ctx, input)
