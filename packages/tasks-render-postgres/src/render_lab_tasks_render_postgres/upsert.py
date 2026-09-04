from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PG_RETRY
from .types import UpsertInput, UpsertResult


async def upsert_impl(
    ctx: TaskContext, input: UpsertInput, *, deps: Deps | None = None
) -> UpsertResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_postgres.upsert(input)


@app.task(name="postgres.upsert", retry=PG_RETRY)
async def upsert(ctx: TaskContext, input: UpsertInput) -> UpsertResult:
    return await upsert_impl(ctx, input)
