from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PROVISION_RETRY
from .types import KeyValueDTO, ProvisionKeyValueInput


async def provision_key_value_impl(
    ctx: TaskContext, input: ProvisionKeyValueInput, *, deps: Deps | None = None
) -> KeyValueDTO:
    async with dependencies(deps) as resolved:
        return await resolved.render.provision_key_value(input)


@app.task(name="render.provisionKeyValue", retry=PROVISION_RETRY)
async def provision_key_value(ctx: TaskContext, input: ProvisionKeyValueInput) -> KeyValueDTO:
    return await provision_key_value_impl(ctx, input)
