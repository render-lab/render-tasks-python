from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PINECONE_PROVISION_RETRY
from .types import IndexDTO, ProvisionIndexInput


async def provision_index_impl(
    ctx: TaskContext, input: ProvisionIndexInput, *, deps: Deps | None = None
) -> IndexDTO:
    async with dependencies(deps) as resolved:
        return await resolved.pinecone.provision_index(input)


@app.task(name="pinecone.provisionIndex", retry=PINECONE_PROVISION_RETRY)
async def provision_index(ctx: TaskContext, input: ProvisionIndexInput) -> IndexDTO:
    return await provision_index_impl(ctx, input)
