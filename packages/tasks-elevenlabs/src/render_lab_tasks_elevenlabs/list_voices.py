from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_READ_RETRY
from .types import ListVoicesInput, ListVoicesResult


async def list_voices_impl(
    ctx: TaskContext, input: ListVoicesInput, *, deps: Deps | None = None
) -> ListVoicesResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.list_voices(input)


@app.task(name="elevenlabs.listVoices", retry=ELEVENLABS_READ_RETRY)
async def list_voices(ctx: TaskContext, input: ListVoicesInput) -> ListVoicesResult:
    return await list_voices_impl(ctx, input)
