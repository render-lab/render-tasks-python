import math
import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypedDict

from render_lab_tasks_llm.json import count_or_default
from render_lab_tasks_llm.types import LabelOption

DEFAULT_LABELS: list[LabelOption] = [
    {"name": "bug", "description": "A defect or something not working as intended."},
    {"name": "enhancement", "description": "A feature request or improvement."},
    {"name": "documentation", "description": "Docs, examples, or clarity issues."},
    {"name": "question", "description": "A support question or how-to."},
    {"name": "needs-triage", "description": "Unclear or off-topic; a human should look."},
]


class TriageInput(TypedDict, total=False):
    repo: str | None
    sinceISO: str | None
    labels: list[LabelOption] | None
    maxLabelsPerIssue: int | None
    maxIssues: int | None
    dryRun: bool | None
    slackChannel: str | None
    model: str | None


@dataclass(frozen=True)
class TriageConfig:
    repo: str
    since_iso: str | None
    labels: list[LabelOption]
    max_labels_per_issue: int
    max_issues: int
    dry_run: bool
    slack_channel: str
    model: str | None


def _count(value: int | None, raw: str | None, default: int, name: str) -> int:
    if value is None and raw is not None:
        try:
            parsed = float(raw.strip() or "0")
        except ValueError:
            # Invalid env strings use the default, as in the TS example.
            value = None
        else:
            if math.isfinite(parsed):
                if not parsed.is_integer():
                    raise ValueError(f"{name} must be an integer")
                value = int(parsed)
    return count_or_default(value, default, name)


def load_config(
    input: TriageInput | None = None,
    env: Mapping[str, str] | None = None,
) -> TriageConfig:
    input = {} if input is None else input
    env = os.environ if env is None else env
    repo = input.get("repo")
    repo = env.get("TRIAGE_REPO") if repo is None else repo
    if not repo:
        raise ValueError("No repo configured. Set TRIAGE_REPO or pass repo to triage.runTriage.")
    dry_run = input.get("dryRun")
    dry_run = env.get("DRY_RUN") != "false" if dry_run is None else dry_run
    if not isinstance(dry_run, bool):
        raise ValueError("dryRun must be a JSON boolean")
    labels = input.get("labels")
    channel = input.get("slackChannel")
    channel = env.get("SLACK_CHANNEL", "#triage") if channel is None else channel
    return TriageConfig(
        repo=repo,
        since_iso=input.get("sinceISO")
        if input.get("sinceISO") is not None
        else env.get("TRIAGE_SINCE"),
        labels=[label.copy() for label in (DEFAULT_LABELS if labels is None else labels)],
        max_labels_per_issue=_count(
            input.get("maxLabelsPerIssue"), env.get("TRIAGE_MAX_LABELS"), 3, "maxLabelsPerIssue"
        ),
        max_issues=_count(input.get("maxIssues"), env.get("TRIAGE_MAX_ISSUES"), 20, "maxIssues"),
        dry_run=dry_run,
        slack_channel=channel,
        model=input.get("model") if input.get("model") is not None else env.get("LLM_MODEL"),
    )
