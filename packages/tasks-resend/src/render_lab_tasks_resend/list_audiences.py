from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EMAIL_RETRY
from .types import AudienceDTO, ListAudiencesInput


async def list_audiences_impl(
    ctx: TaskContext, input: ListAudiencesInput, *, deps: Deps | None = None
) -> list[AudienceDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.resend.list_audiences(input)


@app.task(name="resend.listAudiences", retry=EMAIL_RETRY)
async def list_audiences(ctx: TaskContext, input: ListAudiencesInput) -> list[AudienceDTO]:
    return await list_audiences_impl(ctx, input)
