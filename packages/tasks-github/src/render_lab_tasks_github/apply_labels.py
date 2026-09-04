from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies, parse_repo
from .retry import GITHUB_RETRY
from .types import ApplyLabelsInput, ApplyLabelsResult


async def apply_labels_impl(
    ctx: TaskContext, input: ApplyLabelsInput, *, deps: GitHubDeps | None = None
) -> ApplyLabelsResult:
    """Add labels. The caller decides whether a workflow is a dry run."""
    owner, repo = parse_repo(input["repo"])
    async with github_dependencies(deps) as resolved:
        await resolved.github.add_labels(owner, repo, input["issueNumber"], input["labels"])
    return {"issueNumber": input["issueNumber"], "labels": list(input["labels"])}


@app.task(name="github.applyLabels", retry=GITHUB_RETRY)
async def apply_labels(ctx: TaskContext, input: ApplyLabelsInput) -> ApplyLabelsResult:
    return await apply_labels_impl(ctx, input)
