from typing import NotRequired, TypedDict

from render import TaskContext, Workflows
from render_lab_tasks_github.tasks import app as github_app
from render_lab_tasks_github.tasks import list_new_issues
from render_lab_tasks_github.types import ListNewIssuesInput
from render_lab_tasks_slack.tasks import app as slack_app
from render_lab_tasks_slack.tasks import post_message
from render_lab_tasks_slack.types import PostMessageInput

app = Workflows.from_workflows(github_app, slack_app)


class DigestInput(TypedDict):
    repo: str
    limit: NotRequired[int | None]
    sinceISO: NotRequired[str]
    channel: NotRequired[str]


class DigestResult(TypedDict):
    repo: str
    issuesProcessed: int
    digestDelivered: bool


@app.task(name="example.issueDigest")
async def issue_digest(ctx: TaskContext, input: DigestInput) -> DigestResult:
    query: ListNewIssuesInput = {"repo": input["repo"], "limit": input.get("limit", 5)}
    if "sinceISO" in input:
        query["sinceISO"] = input["sinceISO"]
    issues = await ctx.run(list_new_issues, query)
    # SDK 1.0.1 unwraps singleton list results; see ADR-0005.
    if isinstance(issues, dict):
        issues = [issues]
    message: PostMessageInput = {
        "text": f"{input['repo']}: {len(issues)} open issues",
        "title": "Issue digest",
        "markdown": "\n".join(
            f"<{item['url']}|#{item['number']}> {item['title']}" for item in issues
        )
        or "No matching issues.",
    }
    if "channel" in input:
        message["channel"] = input["channel"]
    delivery = await ctx.run(post_message, message)
    return {
        "repo": input["repo"],
        "issuesProcessed": len(issues),
        "digestDelivered": delivery["delivered"],
    }


if __name__ == "__main__":
    app.start()
