# render-lab-tasks-launchdarkly

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 12 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/launchdarkly/#verification)

**Before running these operations**

- `launchdarkly.applyApprovalRequest`, `launchdarkly.scheduleFlagChange`, `launchdarkly.setFlagEnabled`, `launchdarkly.setFlagRollout`, `launchdarkly.addFlagTarget`, `launchdarkly.removeFlagTarget` — Flag changes can affect live users. Check the environment, targeting rules and rollback plan before applying a change.
<!-- verification:end -->

Unreleased Python port: **12 registered tasks** from
[render-lab/render-tasks](https://github.com/render-lab/render-tasks/tree/45f9c2d44bd28e01ae9813e0d2ff56ee6c533816/packages/tasks-launchdarkly).
Python 3.12+, Render SDK 1.0.1. Requires core 0.1.1 or later.

From the repository root:

```sh
uv sync --all-packages --locked
```

Import `render_lab_tasks_launchdarkly.tasks` to register tasks. The package root is inert.
Compose the exported `app` with `Workflows.from_workflows`; call tasks through
`ctx.run`. Every operation also exports `*_impl(ctx, input, *, deps=None)` for
injection. `Client(http, env)` accepts a caller-owned HTTPX client, and
`Deps(launchdarkly=client)` injects it. Default dependencies open and close the HTTP
client per invocation; credentials are read lazily at use. No HTTP retries or
background vendor polling occur; `retry.py` owns the durable retry policies.

## Task surface

| Registered task | Python export |
| --- | --- |
| `launchdarkly.addFlagTarget` | `add_flag_target` |
| `launchdarkly.applyApprovalRequest` | `apply_approval_request` |
| `launchdarkly.awaitApproval` | `await_approval` |
| `launchdarkly.createApprovalRequest` | `create_approval_request` |
| `launchdarkly.createFlag` | `create_flag` |
| `launchdarkly.getApprovalRequest` | `get_approval_request` |
| `launchdarkly.getFlag` | `get_flag` |
| `launchdarkly.removeFlagTarget` | `remove_flag_target` |
| `launchdarkly.reviewApprovalRequest` | `review_approval_request` |
| `launchdarkly.scheduleFlagChange` | `schedule_flag_change` |
| `launchdarkly.setFlagEnabled` | `set_flag_enabled` |
| `launchdarkly.setFlagRollout` | `set_flag_rollout` |

Typed JSON inputs and results are in `types.py`. Task names and JSON field names
match the pinned source; Python function names use snake_case.

## Environment

| Variable | Requirement |
| --- | --- |
| `LAUNCHDARKLY_ACCESS_TOKEN` | Required; REST API token, not a client-side SDK key. |

## Behavior and limits

Flag updates fetch current state and use an environment-scoped semantic PATCH. set_flag_enabled skips a write when the value already matches. Rollout weights must be nonnegative integers totaling 100000; other convergent changes may still send a PATCH on replay. Approval and scheduled-change routes use the beta API header. A GET followed by PATCH is not a version-conditional transaction. Review/apply permissions and stale-version behavior remain unverified.

## Verification

All registered tasks have hermetic contract fixtures executed independently against
the pinned TS implementation. SDK-backed tasks also have explicit HTTP request
fixtures. See `tests/test_batch3_contracts.py` and `tests/test_batch3_edges.py`.
These are not live vendor results.

Vendor webhooks subpaths and other registration-free TS exports are outside this
batch unless explicitly listed above. Full registered-task coverage does not
imply all supporting exports are ported.

Pending scopes, test resources, replay, and hosted checks are in the
[live-testing backlog](https://github.com/render-lab/render-tasks-python/issues/1)
and [verification tracker](../../docs/verification-tracker.md).

## Webhook adapter

`render_lab_tasks_launchdarkly.webhooks.launchdarkly_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `LAUNCHDARKLY_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.

## Installation

```sh
pip install render-lab-tasks-launchdarkly
```
