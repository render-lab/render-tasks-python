from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_NO_RETRY
from .types import TransformVoiceInput, TransformVoiceResult


async def transform_voice_impl(
    ctx: TaskContext, input: TransformVoiceInput, *, deps: Deps | None = None
) -> TransformVoiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.transform_voice(input)


@app.task(name="elevenlabs.transformVoice", retry=ELEVENLABS_NO_RETRY)
async def transform_voice(ctx: TaskContext, input: TransformVoiceInput) -> TransformVoiceResult:
    return await transform_voice_impl(ctx, input)
