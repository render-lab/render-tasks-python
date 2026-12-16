from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import SLACK_NO_RETRY
from .types import UploadFileInput, UploadFileResult


async def upload_file_impl(
    ctx: TaskContext, input: UploadFileInput, *, deps: SlackDeps | None = None
) -> UploadFileResult:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).upload_file(input)


@app.task(name="slack.uploadFile", retry=SLACK_NO_RETRY)
async def upload_file(ctx: TaskContext, input: UploadFileInput) -> UploadFileResult:
    return await upload_file_impl(ctx, input)
