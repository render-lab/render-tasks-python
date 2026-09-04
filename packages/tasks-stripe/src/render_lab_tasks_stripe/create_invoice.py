from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import CreateInvoiceInput, InvoiceDTO


async def create_invoice_impl(
    ctx: TaskContext, input: CreateInvoiceInput, *, deps: Deps | None = None
) -> InvoiceDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.create_invoice(input)


@app.task(name="stripe.createInvoice", retry=STRIPE_RETRY)
async def create_invoice(ctx: TaskContext, input: CreateInvoiceInput) -> InvoiceDTO:
    return await create_invoice_impl(ctx, input)
