from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import Contact, GetContactInput


async def get_contact_impl(
    ctx: TaskContext, input: GetContactInput, *, deps: Deps | None = None
) -> Contact:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.get_contact(input)


@app.task(name="intercom.getContact", retry=INTERCOM_RETRY)
async def get_contact(ctx: TaskContext, input: GetContactInput) -> Contact:
    return await get_contact_impl(ctx, input)
