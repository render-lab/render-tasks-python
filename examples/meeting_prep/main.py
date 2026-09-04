"""Read calendar events and Drive references, optionally save a Gmail briefing draft."""

from typing import NotRequired, TypedDict

from render import TaskContext, Workflows
from render_lab_tasks_gcal.tasks import app as gcal_app
from render_lab_tasks_gcal.tasks import list_events
from render_lab_tasks_gdrive.tasks import app as gdrive_app
from render_lab_tasks_gdrive.tasks import search
from render_lab_tasks_gmail.tasks import app as gmail_app
from render_lab_tasks_gmail.tasks import draft

app = Workflows.from_workflows(gcal_app, gdrive_app, gmail_app)


class PrepInput(TypedDict):
    timeMin: str
    timeMax: str
    driveQuery: str
    calendarId: NotRequired[str]
    to: NotRequired[str]
    dryRun: NotRequired[bool]


class PrepResult(TypedDict):
    events: int
    files: int
    body: str
    dryRun: bool
    draftId: NotRequired[str]


@app.task(name="meetings.prepareBriefing")
async def prepare_briefing(ctx: TaskContext, input: PrepInput) -> PrepResult:
    dry_run = input.get("dryRun", True)
    if not isinstance(dry_run, bool):
        raise ValueError("dryRun must be a boolean")
    if not dry_run and not input.get("to"):
        raise ValueError("to is required when creating a draft")
    events = await ctx.run(
        list_events,
        {
            "calendarId": input.get("calendarId", "primary"),
            "timeMin": input["timeMin"],
            "timeMax": input["timeMax"],
            "limit": 10,
        },
    )
    files = await ctx.run(search, {"query": input["driveQuery"], "limit": 5})
    # SDK 1.0.1 unwraps singleton list results; normalize at this example boundary.
    if isinstance(events, dict):
        events = [events]
    if isinstance(files, dict):
        files = [files]
    lines = ["Meetings"]
    lines.extend(f"- {event['start']}: {event['summary']}" for event in events)
    lines.append("\nReference files")
    lines.extend(f"- {file['name']}: {file['webViewLink']}" for file in files)
    body = "\n".join(lines)
    result: PrepResult = {
        "events": len(events),
        "files": len(files),
        "body": body,
        "dryRun": dry_run,
    }
    if not dry_run:
        saved = await ctx.run(
            draft, {"to": input["to"], "subject": "Meeting briefing", "body": body}
        )
        result["draftId"] = saved["draftId"]
    return result


if __name__ == "__main__":
    app.start()
