import re

from .types import PostMessageInput, SlackBlock


def _format_context(item: str) -> str:
    key, separator, value = item.partition(":")
    return f"*{key.strip()}:* {value.strip()}" if separator and key else item


def render_blocks(input: PostMessageInput) -> list[SlackBlock] | None:
    if "blocks" in input:
        return input["blocks"]
    blocks: list[SlackBlock] = []
    if title := input.get("title"):
        blocks.append({"type": "header", "text": {"type": "plain_text", "text": title}})
    if context := input.get("context"):
        blocks.append(
            {
                "type": "context",
                "elements": [
                    {"type": "mrkdwn", "text": "  |  ".join(map(_format_context, context))}
                ],
            }
        )
    if markdown := input.get("markdown"):
        if blocks:
            blocks.append({"type": "divider"})
        blocks.append(
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": re.sub(r"\*\*([^*\n][^*\n]*(?:\n[^*\n]+)?)\*\*", r"*\1*", markdown),
                },
            }
        )
    return blocks or None
