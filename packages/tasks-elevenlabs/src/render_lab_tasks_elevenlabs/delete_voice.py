from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_READ_RETRY
from .types import DeleteVoiceInput, DeleteVoiceResult


async def delete_voice_impl(
    ctx: TaskContext, input: DeleteVoiceInput, *, deps: Deps | None = None
) -> DeleteVoiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.delete_voice(input)


@app.task(name="elevenlabs.deleteVoice", retry=ELEVENLABS_READ_RETRY)
async def delete_voice(ctx: TaskContext, input: DeleteVoiceInput) -> DeleteVoiceResult:
    return await delete_voice_impl(ctx, input)
