from render import TaskContext

from ._app import app
from .client import Deps
from .retry import AWAIT_BUTTON_RETRY
from .types import AwaitButtonInput, AwaitButtonResult


async def await_button_impl(
    ctx: TaskContext, input: AwaitButtonInput, *, deps: Deps | None = None
) -> AwaitButtonResult:
    if deps is None or deps.interactions is None:
        raise ValueError(
            "awaitButton: no interaction source configured. Inject deps.interactions "
            "with an InteractionPort; Discord REST cannot recover button clicks."
        )
    hit = await deps.interactions.find_click(input["messageId"], input.get("customId"))
    if hit is None:
        suffix = f" for {input['customId']}" if input.get("customId") else ""
        raise RuntimeError(f"awaitButton: no click yet on {input['messageId']}{suffix}")
    return {"clicked": True, "userId": hit["userId"], "customId": hit["customId"]}


@app.task(name="discord.awaitButton", retry=AWAIT_BUTTON_RETRY)
async def await_button(ctx: TaskContext, input: AwaitButtonInput) -> AwaitButtonResult:
    return await await_button_impl(ctx, input)
