from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import Contact, UpdateContactInput


async def update_contact_impl(
    ctx: TaskContext, input: UpdateContactInput, *, deps: Deps | None = None
) -> Contact:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.update_contact(input)


@app.task(name="intercom.updateContact", retry=INTERCOM_RETRY)
async def update_contact(ctx: TaskContext, input: UpdateContactInput) -> Contact:
    return await update_contact_impl(ctx, input)
