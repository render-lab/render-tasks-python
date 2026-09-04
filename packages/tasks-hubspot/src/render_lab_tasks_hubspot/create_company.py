from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import CreateCompanyInput, CreateCompanyResult


async def create_company_impl(
    ctx: TaskContext, input: CreateCompanyInput, *, deps: Deps | None = None
) -> CreateCompanyResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.create_company(input)


@app.task(name="hubspot.createCompany", retry=HUBSPOT_RETRY)
async def create_company(ctx: TaskContext, input: CreateCompanyInput) -> CreateCompanyResult:
    return await create_company_impl(ctx, input)
