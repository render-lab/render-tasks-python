"""Start approval.waitForApproval with the Render SDK 1.14 or later."""

from __future__ import annotations

import os
from typing import NotRequired, TypedDict

import httpx
from render import FlowContext, Workflows
from render_lab_tasks_slack.client import SlackWebAPI
from render_lab_tasks_slack.retry import SLACK_RETRY
from render_lab_tasks_slack.tasks import app as slack_app
from render_lab_tasks_slack.tasks import open_thread, post_message
from render_lab_tasks_slack.types import ThreadRef

app = Workflows.from_workflows(slack_app)


class ApprovalInput(TypedDict):
    channel: NotRequired[str]
    text: NotRequired[str]
    emoji: NotRequired[str]


class ApprovalConfig(TypedDict):
    channel: str
    text: str
    emoji: str


class ApprovalResult(ThreadRef):
    approved: bool
    approvers: list[str]


def load_config(input: ApprovalInput) -> ApprovalConfig:
    channel = input.get("channel", os.environ.get("SLACK_CHANNEL", ""))
    if not channel:
        raise ValueError("Set SLACK_CHANNEL or pass a channel.")
    emoji = input.get("emoji", os.environ.get("APPROVAL_EMOJI", "white_check_mark"))
    return {
        "channel": channel,
        "emoji": emoji,
        "text": input.get(
            "text",
            os.environ.get(
                "APPROVAL_TEXT", f"Approval requested. React with :{emoji}: to approve."
            ),
        ),
    }


async def read_approvers(thread: ThreadRef, emoji: str) -> list[str] | None:
    async with httpx.AsyncClient(timeout=30) as http:
        reaction = await SlackWebAPI(http).get_reaction({**thread, "emoji": emoji})
    return reaction["users"] if reaction is not None else None


@app.flow(name="approval.waitForApproval")
async def approval_flow(ctx: FlowContext, input: ApprovalInput | None = None) -> ApprovalResult:
    config = await ctx.step("loadConfig", load_config, input or {})
    thread = await ctx.invoke(open_thread, {"channel": config["channel"], "text": config["text"]})
    for poll in range(361):
        if poll:
            await ctx.sleep("10s")
        users = await ctx.step(
            "readApprovers", read_approvers, thread, config["emoji"], retry=SLACK_RETRY
        )
        if users is not None:
            who = ", ".join(f"<@{user}>" for user in users) or "someone"
            await ctx.invoke(
                post_message,
                {"channel": thread["channel"], "text": f"Approved by {who} :{config['emoji']}:"},
            )
            return {**thread, "approved": True, "approvers": users}
    return {**thread, "approved": False, "approvers": []}


if __name__ == "__main__":
    app.start()
