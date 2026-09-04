from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_NO_RETRY
from .types import IsolateAudioInput, IsolateAudioResult


async def isolate_audio_impl(
    ctx: TaskContext, input: IsolateAudioInput, *, deps: Deps | None = None
) -> IsolateAudioResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.isolate_audio(input)


@app.task(name="elevenlabs.isolateAudio", retry=ELEVENLABS_NO_RETRY)
async def isolate_audio(ctx: TaskContext, input: IsolateAudioInput) -> IsolateAudioResult:
    return await isolate_audio_impl(ctx, input)
