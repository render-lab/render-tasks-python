from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import CommentOnIssueInput, CommentResult


async def comment_on_issue_impl(
    ctx: TaskContext, input: CommentOnIssueInput, *, deps: GitHubDeps | None = None
) -> CommentResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.comment_on_issue(input)


@app.task(name="github.commentOnIssue", retry=GITHUB_RETRY)
async def comment_on_issue(ctx: TaskContext, input: CommentOnIssueInput) -> CommentResult:
    return await comment_on_issue_impl(ctx, input)
