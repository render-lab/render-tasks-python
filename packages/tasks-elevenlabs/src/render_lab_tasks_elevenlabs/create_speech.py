from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_NO_RETRY
from .types import CreateSpeechInput, CreateSpeechResult


async def create_speech_impl(
    ctx: TaskContext, input: CreateSpeechInput, *, deps: Deps | None = None
) -> CreateSpeechResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.create_speech(input)


@app.task(name="elevenlabs.createSpeech", retry=ELEVENLABS_NO_RETRY)
async def create_speech(ctx: TaskContext, input: CreateSpeechInput) -> CreateSpeechResult:
    return await create_speech_impl(ctx, input)
