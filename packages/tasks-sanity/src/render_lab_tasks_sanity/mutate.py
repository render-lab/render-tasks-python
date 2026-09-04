from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import MutateInput, MutateResult


async def mutate_impl(
    ctx: TaskContext, input: MutateInput, *, deps: Deps | None = None
) -> MutateResult:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.mutate(input)


@app.task(name="sanity.mutate", retry=SANITY_RETRY)
async def mutate(ctx: TaskContext, input: MutateInput) -> MutateResult:
    return await mutate_impl(ctx, input)
