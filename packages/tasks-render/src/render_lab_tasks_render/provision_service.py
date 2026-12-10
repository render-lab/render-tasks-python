"""Reconcile once and give the read-only child the resulting deploy ID."""

from render import TaskContext

from ._app import app
from .await_deploy import await_deploy
from .await_initial_deploy_id import await_initial_deploy_id, await_initial_deploy_id_impl
from .client import Deps
from .ensure_service import ensure_service
from .retry import ORCHESTRATOR_RETRY
from .types import AwaitDeployInput, GetServiceInput, ProvisionServiceInput, ProvisionServiceResult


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
        service: GetServiceInput = {"serviceId": ensured["service"]["id"]}
        deploy_id = (
            await ctx.run(await_initial_deploy_id, service)
            if deps is None
            else await await_initial_deploy_id_impl(ctx, service, deps=deps)
        )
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
