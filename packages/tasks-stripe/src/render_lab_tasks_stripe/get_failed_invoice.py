from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import GetFailedInvoiceInput, InvoiceDTO


async def get_failed_invoice_impl(
    ctx: TaskContext, input: GetFailedInvoiceInput, *, deps: Deps | None = None
) -> InvoiceDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.get_failed_invoice(input)


@app.task(name="stripe.getFailedInvoice", retry=STRIPE_RETRY)
async def get_failed_invoice(ctx: TaskContext, input: GetFailedInvoiceInput) -> InvoiceDTO:
    return await get_failed_invoice_impl(ctx, input)
