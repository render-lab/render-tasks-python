from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDFLARE_RETRY
from .types import DnsUpsertInput, DnsUpsertResult


async def dns_upsert_impl(
    ctx: TaskContext, input: DnsUpsertInput, *, deps: Deps | None = None
) -> DnsUpsertResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudflare.dns_upsert(input)


@app.task(name="cloudflare.dnsUpsert", retry=CLOUDFLARE_RETRY)
async def dns_upsert(ctx: TaskContext, input: DnsUpsertInput) -> DnsUpsertResult:
    return await dns_upsert_impl(ctx, input)
