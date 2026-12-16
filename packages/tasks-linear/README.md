# render-lab-tasks-linear

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 12 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/linear/#verification)

**Before running these operations**

- `linear.commentOnIssue`, `linear.assignIssue`, `linear.moveIssue`, `linear.setPriority` — Changes may notify teammates or start automations. Confirm the workspace and issue ID first.
<!-- verification:end -->

Python port of all 12 registered tasks in the pinned TypeScript pack at
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`. Python 3.12+.

From the repository, install this pack and its supporting core together:

```sh
pip install render-lab-tasks-linear
```

Import task definitions from `render_lab_tasks_linear.tasks`. Combine its `app` with
other pack apps using `Workflows.from_workflows(...)` and call tasks with
`await ctx.run(task, input)`. Package roots do not register tasks. JSON fields
retain the TS spelling; Python functions use snake_case.

## Tasks

| Registered name | Python export (also exposes `_impl`) |
| --- | --- |
| `linear.addLabel` | `add_label` |
| `linear.assignIssue` | `assign_issue` |
| `linear.commentOnIssue` | `comment_on_issue` |
| `linear.createIssue` | `create_issue` |
| `linear.createProject` | `create_project` |
| `linear.getIssue` | `get_issue` |
| `linear.linkPR` | `link_pr` |
| `linear.listCycleIssues` | `list_cycle_issues` |
| `linear.listTeams` | `list_teams` |
| `linear.moveIssue` | `move_issue` |
| `linear.searchIssues` | `search_issues` |
| `linear.setPriority` | `set_priority` |

## Dependencies and retries

Raw implementations accept context first and keyword-only `deps`. The `.client`
module exports typed `Port`, `Deps`, and `Client` classes (also vendor-named aliases).
Inject a fake port, or pass a caller-owned `httpx.AsyncClient` to `Client` for custom
transport/configuration. Default dependencies close their HTTP clients after the
operation. Credentials resolve at first use. HTTP and SDK retries are disabled;
`retry.py` owns durable retry settings. DTO types live in `.types`.

## Environment

| Variable | Contract |
| --- | --- |
| `LINEAR_API_KEY` | Required personal API key for GraphQL calls. |

## Verification and limitations

The adapter sends GraphQL directly and checks errors even on HTTP 200. addLabel reads and unions existing labels before updating; it is not atomic. An absent active cycle returns an empty list. The optional TS webhook adapter is deferred until the Python triggers contract is ported.

Shared JSON fixtures compare the Python task output with the actual pinned TS
implementation. REST fixtures also compare HTTP requests; HubSpot and Linear
fixtures compare source SDK arguments with HTTP payloads/GraphQL variables.
No live vendor calls were made for this batch. Registered-task parity does not
claim live readiness or all supporting TS exports. See the root verification
tracker and docs/porting-batches.md. Licensed under MIT.

[API reference](https://linear.app/developers/graphql).

## Webhook adapter

`render_lab_tasks_linear.webhooks.linear_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `LINEAR_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.
