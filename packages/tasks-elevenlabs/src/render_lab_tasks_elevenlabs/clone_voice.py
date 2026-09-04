from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_NO_RETRY
from .types import CloneVoiceInput, CloneVoiceResult


async def clone_voice_impl(
    ctx: TaskContext, input: CloneVoiceInput, *, deps: Deps | None = None
) -> CloneVoiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.clone_voice(input)


@app.task(name="elevenlabs.cloneVoice", retry=ELEVENLABS_NO_RETRY)
async def clone_voice(ctx: TaskContext, input: CloneVoiceInput) -> CloneVoiceResult:
    return await clone_voice_impl(ctx, input)
