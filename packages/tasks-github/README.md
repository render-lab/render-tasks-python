# render-lab-tasks-github

<!-- verification:start -->
> **Experimental · Hosted verified · Python**
> 26/26 operations passed live checks, 26 on Render. Latest 2026-12-14. Results may predate this release.
> Checks used both direct authentication and a relay. Verify your token’s permissions for the target repository.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/github/#verification)

**Before running these operations**

- `github.deleteRepository`, `github.deleteBranch` — Check the repository owner, name and branch before deletion. Use a disposable repository and keep a backup.
- `github.commitFile`, `github.commitFiles`, `github.mergeWhenGreen`, `github.dispatchWorkflow`, `github.updateRepository` — These actions can trigger deployments or change repository access. Check the target ref, permissions and required checks first.
- `github.ensureOrganizationRepository` — Check the organization and set visibility explicitly before creating or reusing a repository. Use a private test repository.
- `github.commentOnIssue`, `github.createIssue`, `github.openPR`, `github.reviewPR` — Comments and reviews can notify users and disclose private details. Check the repository visibility and mentions before posting.
<!-- verification:end -->

GitHub tasks for Render Workflows. Version 0.1.1 implements all 26 registered
tasks and the registration-free webhook adapter. Version 0.1.0 contained only
the original issue-list/label subset.

Install from [PyPI](https://pypi.org/project/render-lab-tasks-github/) with Python 3.12+:

```sh
pip install render-lab-tasks-github
```

```python
from render import TaskContext, Workflows
from render_lab_tasks_github.tasks import app as github_app, list_new_issues

app = Workflows.from_workflows(github_app)


@app.task(name="example.readIssues")
async def read_issues(ctx: TaskContext):
    return await ctx.run(list_new_issues, {"repo": "render-oss/sdk", "limit": 5})
```

Call `app.start()` from the workflow entry point. Raw `list_new_issues_impl` and
`apply_labels_impl` are also exported from `.tasks`; inject `GitHubDeps` with a
`GitHubPort` fake to test or wrap under your own task name. Do not call a wrapped
task directly. Use `await ctx.run(task, input)`.

## Contract

`list_new_issues` takes `repo` (`owner/name`), optional `sinceISO`, and optional
nonnegative integer `limit` (default 50; explicit null also selects 50, matching
TypeScript). Returns plain issue dictionaries with
`number`, `title`, `body`, `url`, `labels`, `createdAt`, and nullable `author`.
Lists open issues newest-created first, skips pull requests, and follows pages
until the requested issue count or the end. `sinceISO` filters by GitHub's
updated-since behavior, matching the TS adapter. Zero limit performs no request.

`apply_labels` takes `repo`, `issueNumber`, and `labels`. Returns `issueNumber`
and the requested `labels`. An empty label list makes no HTTP request. This task
writes when called; dry-run decisions belong to the workflow caller.

## Environment

| Variable | Required | Purpose |
| --- | --- | --- |
| GITHUB_TOKEN | For writes/private repos; optional for public reads | GitHub token with permissions for the requested repository/operation |

Credentials are read during calls, never at import. GitHub responses determine
permission failures. HTTPX uses a 30-second timeout and no automatic retries.
Render retries failed tasks up to three times with a 1000 ms base delay and 2x
backoff. Pagination may make multiple requests within an attempt; writes may be
retried and callers must account for vendor idempotency.

## Render SDK 1.0.1 result limitation

The raw implementation always returns a list. The pinned SDK unwraps a singleton
list after a durable child run, so consumers should normalize the result:

```python
issues = await ctx.run(list_new_issues, {"repo": "owner/repo", "limit": 5})
if isinstance(issues, dict):
    issues = [issues]
```

Both examples include this workaround. See [ADR-0005](../../docs/adr/0005-sdk-singleton-list-results.md).

## Repository and PR operations

The expanded pack covers repositories, organization inventory, branches, file
reads/writes, atomic multi-file commits, PRs/reviews/merges, workflow dispatch,
search, and issue comments/updates. Raw implementations accept `GitHubDeps`.
`GITHUB_TOKEN` remains lazy; public reads can run unauthenticated. Search and
writes require the appropriate token permissions.

`commit_files` rejects empty/duplicate/traversing paths, limits decoded content
to 3,500,000 bytes, and optionally checks the expected branch head. It creates
blobs/tree/commit before updating the branch without forcing it. Branch creation
and deletion handle already-existing/missing resources. `merge_when_green`
performs one checks/status read per attempt before merging. Hosted checks used disposable repositories for writes and merges.

## Webhook adapter

`render_lab_tasks_github.webhooks.github_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `GITHUB_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.

## Merge checks

`github.mergeWhenGreen` waits for at least one check run or commit status. It reads
all check pages and sends the checked head SHA with the merge. A changed head
requires a fresh check. Keep branch protection enabled for required reviews and
checks that have yet to start.
