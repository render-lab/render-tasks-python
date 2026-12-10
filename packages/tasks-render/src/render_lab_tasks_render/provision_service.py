"""Reconcile once and give the read-only child the resulting deploy ID."""

from render import TaskContext

from ._app import app
from .await_deploy import await_deploy
from .client import Deps, dependencies
from .ensure_service import ensure_service
from .retry import ORCHESTRATOR_RETRY
from .types import AwaitDeployInput, ProvisionServiceInput, ProvisionServiceResult


async def provision_service_impl(
    ctx: TaskContext, input: ProvisionServiceInput, *, deps: Deps | None = None
) -> ProvisionServiceResult:
    if input["type"] == "static_site" and not input.get("repo"):
        raise ValueError("render.provisionService static sites require { repo }.")
    if not input.get("repo") and not (input["type"] == "private_service" and input.get("image")):
        raise ValueError(
            "render.provisionService requires a source: pass { repo } or supported { image }."
        )
    if deps is None:
        ensured = await ctx.run(ensure_service, input)
    elif deps.ensure_service is not None:
        ensured = await deps.ensure_service(input)
    else:
        ensured = await deps.render.ensure_service(input)
    deploy_id = ensured["deployId"]
    if not deploy_id:
        async with dependencies(deps) as resolved:
            deploy_id = await resolved.render.wait_for_initial_deploy_id(ensured["service"]["id"])
    if not deploy_id:
        raise ValueError(f'Service "{input["name"]}" still deploying (no deploy yet)')
    query: AwaitDeployInput = {
        "serviceId": ensured["service"]["id"],
        "deployId": deploy_id,
        "returnOnFailure": True,
    }
    observed = (
        await ctx.run(await_deploy, query)
        if deps is None
        else await deps.render.await_deploy(query)
    )
    return {
        **ensured,
        "deployId": deploy_id,
        "status": observed["status"],
        "live": observed["live"],
    }


@app.task(name="render.provisionService", retry=ORCHESTRATOR_RETRY)
async def provision_service(
    ctx: TaskContext, input: ProvisionServiceInput
) -> ProvisionServiceResult:
    return await provision_service_impl(ctx, input)
