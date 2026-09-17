from render import TaskContext

from ._app import app
from .client import SlackDeps, slack_dependencies
from .render import render_blocks
from .retry import SLACK_RETRY
from .types import PostMessageInput, PostMessageResult, WebhookPayload, WebMessageInput


async def post_message_impl(
    ctx: TaskContext, input: PostMessageInput, *, deps: SlackDeps | None = None
) -> PostMessageResult:
    """Post via channel + bot, webhook, or console, in that order."""
    blocks = render_blocks(input)
    async with slack_dependencies(deps) as resolved:
        if input.get("channel") and resolved.web is not None:
            web_input: WebMessageInput = {"channel": input["channel"], "text": input["text"]}
            if blocks is not None:
                web_input["blocks"] = blocks
            if "unfurlLinks" in input:
                web_input["unfurlLinks"] = input["unfurlLinks"]
            if "unfurlMedia" in input:
                web_input["unfurlMedia"] = input["unfurlMedia"]
            ref = await resolved.web.post_message(web_input)
            return {"delivered": True, "channel": ref["channel"], "ts": ref["ts"]}
        payload: WebhookPayload = {"text": input["text"]}
        if blocks is not None:
            payload["blocks"] = blocks
        if "attachments" in input:
            payload["attachments"] = input["attachments"]
        if "username" in input:
            payload["username"] = input["username"]
        if "channel" in input:
            payload["channel"] = input["channel"]
        if "unfurlLinks" in input:
            payload["unfurlLinks"] = input["unfurlLinks"]
        if "unfurlMedia" in input:
            payload["unfurlMedia"] = input["unfurlMedia"]
        delivered = await resolved.slack.post(payload)
        result: PostMessageResult = {"delivered": delivered}
        if "channel" in input:
            result["channel"] = input["channel"]
        return result


@app.task(name="slack.postMessage", retry=SLACK_RETRY)
async def post_message(ctx: TaskContext, input: PostMessageInput) -> PostMessageResult:
    return await post_message_impl(ctx, input)
