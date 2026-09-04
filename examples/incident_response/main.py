from typing import NotRequired, TypedDict

from render import TaskContext, Workflows
from render_lab_tasks_discord.tasks import app as discord_app
from render_lab_tasks_discord.tasks import post_message
from render_lab_tasks_jira.tasks import app as jira_app
from render_lab_tasks_jira.tasks import create_issue
from render_lab_tasks_pagerduty.tasks import app as pagerduty_app
from render_lab_tasks_pagerduty.tasks import trigger
from render_lab_tasks_sentry.tasks import app as sentry_app
from render_lab_tasks_sentry.tasks import list_new_errors

app = Workflows.from_workflows(sentry_app, jira_app, pagerduty_app, discord_app)


class IncidentInput(TypedDict):
    sentryProject: str
    jiraProjectKey: NotRequired[str]
    discordChannelId: NotRequired[str]
    limit: NotRequired[int]
    dryRun: NotRequired[bool]


class IncidentLink(TypedDict):
    sentryIssueId: str
    jiraKey: NotRequired[str]
    pagerDutyDedupKey: NotRequired[str]


class IncidentResult(TypedDict):
    dryRun: bool
    issuesProcessed: int
    incidents: list[IncidentLink]


@app.task(name="incidents.routeErrors")
async def route_errors(ctx: TaskContext, input: IncidentInput) -> IncidentResult:
    dry_run = input.get("dryRun", True)
    limit = input.get("limit", 5)
    if not isinstance(dry_run, bool):
        raise ValueError("dryRun must be a boolean")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 0 <= limit <= 100:
        raise ValueError("limit must be an integer between 0 and 100")
    if not dry_run and (not input.get("jiraProjectKey") or not input.get("discordChannelId")):
        raise ValueError("jiraProjectKey and discordChannelId are required for live writes")
    if limit == 0:
        return {"dryRun": dry_run, "issuesProcessed": 0, "incidents": []}
    errors = await ctx.run(
        list_new_errors,
        {"project": input["sentryProject"], "query": "is:unresolved", "limit": limit},
    )
    # Render SDK 1.0.1 unwraps singleton list results (ADR-0005).
    if isinstance(errors, dict):
        errors = [errors]
    incidents: list[IncidentLink] = []
    for error in errors[:limit]:
        entry: IncidentLink = {"sentryIssueId": error["id"]}
        if not dry_run:
            ticket = await ctx.run(
                create_issue,
                {
                    "projectKey": input["jiraProjectKey"],
                    "summary": error["title"],
                    "description": error["permalink"],
                    "issueType": "Bug",
                },
            )
            event = await ctx.run(
                trigger,
                {
                    "summary": error["title"],
                    "source": "sentry",
                    "severity": "error",
                    "dedupKey": "sentry:" + error["id"],
                    "details": {"jira": ticket["url"], "sentry": error["permalink"]},
                },
            )
            await ctx.run(
                post_message,
                {
                    "channelId": input["discordChannelId"],
                    "content": f"{ticket['key']}: {error['title']} {ticket['url']}",
                },
            )
            entry["jiraKey"] = ticket["key"]
            entry["pagerDutyDedupKey"] = event["dedupKey"]
        incidents.append(entry)
    return {"dryRun": dry_run, "issuesProcessed": len(incidents), "incidents": incidents}


if __name__ == "__main__":
    app.start()
