from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDFLARE_RETRY
from .types import DnsRecord, ListDnsRecordsInput


async def list_dns_records_impl(
    ctx: TaskContext, input: ListDnsRecordsInput, *, deps: Deps | None = None
) -> list[DnsRecord]:
    async with dependencies(deps) as resolved:
        return await resolved.cloudflare.list_dns_records(input)


@app.task(name="cloudflare.listDnsRecords", retry=CLOUDFLARE_RETRY)
async def list_dns_records(ctx: TaskContext, input: ListDnsRecordsInput) -> list[DnsRecord]:
    return await list_dns_records_impl(ctx, input)
