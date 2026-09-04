from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import UpsertContactInput, UpsertContactResult


async def upsert_contact_impl(
    ctx: TaskContext, input: UpsertContactInput, *, deps: Deps | None = None
) -> UpsertContactResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.upsert_contact(input)


@app.task(name="hubspot.upsertContact", retry=HUBSPOT_RETRY)
async def upsert_contact(ctx: TaskContext, input: UpsertContactInput) -> UpsertContactResult:
    return await upsert_contact_impl(ctx, input)
