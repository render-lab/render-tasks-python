from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import TagUserInput, TagUserResult


async def tag_user_impl(
    ctx: TaskContext, input: TagUserInput, *, deps: Deps | None = None
) -> TagUserResult:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.tag_user(input)


@app.task(name="intercom.tagUser", retry=INTERCOM_RETRY)
async def tag_user(ctx: TaskContext, input: TagUserInput) -> TagUserResult:
    return await tag_user_impl(ctx, input)
