from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EMAIL_RETRY
from .types import DeliveryStatusInput, DeliveryStatusResult


async def get_delivery_status_impl(
    ctx: TaskContext, input: DeliveryStatusInput, *, deps: Deps | None = None
) -> DeliveryStatusResult:
    async with dependencies(deps) as resolved:
        return await resolved.resend.get_delivery_status(input)


@app.task(name="resend.getDeliveryStatus", retry=EMAIL_RETRY)
async def get_delivery_status(ctx: TaskContext, input: DeliveryStatusInput) -> DeliveryStatusResult:
    return await get_delivery_status_impl(ctx, input)
