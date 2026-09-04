from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import GetContactInput, GetContactResult


async def get_contact_impl(
    ctx: TaskContext, input: GetContactInput, *, deps: Deps | None = None
) -> GetContactResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.get_contact(input)


@app.task(name="hubspot.getContact", retry=HUBSPOT_RETRY)
async def get_contact(ctx: TaskContext, input: GetContactInput) -> GetContactResult:
    return await get_contact_impl(ctx, input)
