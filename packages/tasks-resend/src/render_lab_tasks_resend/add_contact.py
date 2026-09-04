from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EMAIL_RETRY
from .types import AddContactInput, ContactResult


async def add_contact_impl(
    ctx: TaskContext, input: AddContactInput, *, deps: Deps | None = None
) -> ContactResult:
    async with dependencies(deps) as resolved:
        return await resolved.resend.add_contact(input)


@app.task(name="resend.addContact", retry=EMAIL_RETRY)
async def add_contact(ctx: TaskContext, input: AddContactInput) -> ContactResult:
    return await add_contact_impl(ctx, input)
