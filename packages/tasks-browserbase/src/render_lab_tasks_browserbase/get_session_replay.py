from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_READ_RETRY
from .types import GetSessionReplayInput, GetSessionReplayResult


async def get_session_replay_impl(
    ctx: TaskContext, input: GetSessionReplayInput, *, deps: Deps | None = None
) -> GetSessionReplayResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.get_session_replay(input)


@app.task(name="browserbase.getSessionReplay", retry=BROWSERBASE_READ_RETRY)
async def get_session_replay(
    ctx: TaskContext, input: GetSessionReplayInput
) -> GetSessionReplayResult:
    return await get_session_replay_impl(ctx, input)
