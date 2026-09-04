import asyncio
from typing import TypedDict

from render import TaskContext, Workflows
from render_lab_tasks_github.tasks import app as github_app
from render_lab_tasks_github.tasks import apply_labels, list_new_issues
from render_lab_tasks_github.types import ListNewIssuesInput
from render_lab_tasks_llm.tasks import app as llm_app
from render_lab_tasks_llm.tasks import classify, summarize
from render_lab_tasks_slack.tasks import app as slack_app
from render_lab_tasks_slack.tasks import post_message

from .config import TriageInput, load_config

app = Workflows.from_workflows(github_app, llm_app, slack_app)


class IssueClassification(TypedDict):
    number: int
    title: str
    labels: list[str]


class TriageSummary(TypedDict):
    repo: str
    issuesProcessed: int
    dryRun: bool
    labelsApplied: int
    digestDelivered: bool
    perIssue: list[IssueClassification]


@app.task(name="triage.runTriage")
async def run_triage(ctx: TaskContext, input: TriageInput | None = None) -> TriageSummary:
    config = load_config(input)
    query: ListNewIssuesInput = {"repo": config.repo, "limit": config.max_issues}
    if config.since_iso is not None:
        query["sinceISO"] = config.since_iso
    issues = await ctx.run(list_new_issues, query)
    # SDK 1.0.1 unwraps singleton list results; see ADR-0005.
    if isinstance(issues, dict):
        issues = [issues]
    if not issues:
        delivery = await ctx.run(
            post_message,
            {
                "text": f"No new issues to triage in {config.repo}.",
                "channel": config.slack_channel,
            },
        )
        return {
            "repo": config.repo,
            "issuesProcessed": 0,
            "dryRun": config.dry_run,
            "labelsApplied": 0,
            "digestDelivered": delivery["delivered"],
            "perIssue": [],
        }

    classifications = await asyncio.gather(
        *(
            ctx.run(
                classify,
                {
                    "text": f"{issue['title']}\n\n{issue['body']}",
                    "labels": config.labels,
                    "maxLabels": config.max_labels_per_issue,
                    "model": config.model,
                },
            )
            for issue in issues
        )
    )
    per_issue: list[IssueClassification] = [
        {"number": issue["number"], "title": issue["title"], "labels": result["labels"]}
        for issue, result in zip(issues, classifications, strict=True)
    ]
    if not config.dry_run:
        await asyncio.gather(
            *(
                ctx.run(
                    apply_labels,
                    {"repo": config.repo, "issueNumber": item["number"], "labels": item["labels"]},
                )
                for item in per_issue
                if item["labels"]
            )
        )
    applied = 0 if config.dry_run else sum(len(item["labels"]) for item in per_issue)
    digest_input = "\n".join(
        f"#{item['number']} {item['title']} -> [{', '.join(item['labels']) or 'unlabeled'}]"
        for item in per_issue
    )
    summary = await ctx.run(
        summarize,
        {
            "text": digest_input,
            "instructions": f"Write a short triage digest for {config.repo}. "
            "Group by theme and call out anything urgent.",
            "maxWords": 150,
            "model": config.model,
        },
    )
    issue_label = f"{len(issues)} issue{'s' if len(issues) != 1 else ''}"
    mode_suffix = ", dry-run" if config.dry_run else ""
    delivery = await ctx.run(
        post_message,
        {
            "text": f"Issue triage - {config.repo} ({issue_label}{mode_suffix})",
            "title": "Issue triage",
            "context": [
                f"Repo: {config.repo}",
                f"Issues: {len(issues)}",
                f"Mode: {'dry-run' if config.dry_run else 'live'}",
            ],
            "markdown": summary["summary"],
            "channel": config.slack_channel,
        },
    )
    return {
        "repo": config.repo,
        "issuesProcessed": len(issues),
        "dryRun": config.dry_run,
        "labelsApplied": applied,
        "digestDelivered": delivery["delivered"],
        "perIssue": per_issue,
    }


if __name__ == "__main__":
    app.start()
