from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDFLARE_RETRY
from .types import DeleteDnsRecordInput, DeleteDnsRecordResult


async def delete_dns_record_impl(
    ctx: TaskContext, input: DeleteDnsRecordInput, *, deps: Deps | None = None
) -> DeleteDnsRecordResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudflare.delete_dns_record(input)


@app.task(name="cloudflare.deleteDnsRecord", retry=CLOUDFLARE_RETRY)
async def delete_dns_record(ctx: TaskContext, input: DeleteDnsRecordInput) -> DeleteDnsRecordResult:
    return await delete_dns_record_impl(ctx, input)
