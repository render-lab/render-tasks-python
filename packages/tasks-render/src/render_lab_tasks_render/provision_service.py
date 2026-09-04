"""Checkpoint the ensure phase and poll only the resulting deploy."""

from render import TaskContext

from ._app import app
from .client import DEPLOY_FAILED, Deps, dependencies
from .ensure_service import ensure_service
from .retry import PROVISION_RETRY
from .types import ProvisionServiceInput, ProvisionServiceResult


async def provision_service_impl(
    ctx: TaskContext, input: ProvisionServiceInput, *, deps: Deps | None = None
) -> ProvisionServiceResult:
    if input["type"] == "static_site" and not input.get("repo"):
        raise ValueError("render.provisionService static sites require { repo }.")
    if not input.get("repo") and not (input["type"] == "private_service" and input.get("image")):
        raise ValueError(
            "render.provisionService requires a source: pass { repo } or supported { image }."
        )
    # ctx.run checkpoints the wrapped ensure task across durable redispatches.
    if deps is None:
        ensured = await ctx.run(ensure_service, input)
    elif deps.ensure_service is not None:
        ensured = await deps.ensure_service(input)
    else:
        ensured = await deps.render.ensure_service(input)
    if not ensured["deployId"]:
        raise ValueError(f'Service "{input["name"]}" still deploying (no deploy yet)')
    async with dependencies(deps) as resolved:
        status = (await resolved.render.get_deploy(ensured["service"]["id"], ensured["deployId"]))[
            "status"
        ]
    if status != "live" and status not in DEPLOY_FAILED:
        raise ValueError(f'Service "{input["name"]}" still deploying ({status})')
    return {**ensured, "status": status, "live": status == "live"}


@app.task(name="render.provisionService", retry=PROVISION_RETRY)
async def provision_service(
    ctx: TaskContext, input: ProvisionServiceInput
) -> ProvisionServiceResult:
    return await provision_service_impl(ctx, input)
