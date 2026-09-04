from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import SLACK_RETRY
from .types import ScheduleMessageInput, ScheduleMessageResult


async def schedule_message_impl(
    ctx: TaskContext, input: ScheduleMessageInput, *, deps: SlackDeps | None = None
) -> ScheduleMessageResult:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).schedule_message(input)


@app.task(name="slack.scheduleMessage", retry=SLACK_RETRY)
async def schedule_message(ctx: TaskContext, input: ScheduleMessageInput) -> ScheduleMessageResult:
    return await schedule_message_impl(ctx, input)
