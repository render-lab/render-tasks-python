# render-lab-tasks-datadog

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 12 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/datadog/#verification)

**Before running these operations**

- `datadog.scheduleDowntime`, `datadog.cancelDowntime`, `datadog.createIncident`, `datadog.updateIncident` — Downtime can silence alerts and incidents can notify responders. Use a test monitor and confirm the scope and end time.
<!-- verification:end -->

Unreleased Python port: **12 registered tasks** from
[render-lab/render-tasks](https://github.com/render-lab/render-tasks/tree/45f9c2d44bd28e01ae9813e0d2ff56ee6c533816/packages/tasks-datadog).
Python 3.12+, Render SDK 1.0.1. Requires core 0.1.1 or later.

From the repository root:

```sh
uv sync --all-packages --locked
```

Import `render_lab_tasks_datadog.tasks` to register tasks. The package root is inert.
Compose the exported `app` with `Workflows.from_workflows`; call tasks through
`ctx.run`. Every operation also exports `*_impl(ctx, input, *, deps=None)` for
injection. `Client(http, env)` accepts a caller-owned HTTPX client, and
`Deps(datadog=client)` injects it. Default dependencies open and close the HTTP
client per invocation; credentials are read lazily at use. No HTTP retries or
background vendor polling occur; `retry.py` owns the durable retry policies.

## Task surface

| Registered task | Python export |
| --- | --- |
| `datadog.awaitMonitorRecovery` | `await_monitor_recovery` |
| `datadog.cancelDowntime` | `cancel_downtime` |
| `datadog.createIncident` | `create_incident` |
| `datadog.createIncidentTodo` | `create_incident_todo` |
| `datadog.getIncident` | `get_incident` |
| `datadog.getMonitor` | `get_monitor` |
| `datadog.postEvent` | `post_event` |
| `datadog.scheduleDowntime` | `schedule_downtime` |
| `datadog.searchEvents` | `search_events` |
| `datadog.searchMonitors` | `search_monitors` |
| `datadog.updateIncident` | `update_incident` |
| `datadog.updateIncidentTodo` | `update_incident_todo` |

Typed JSON inputs and results are in `types.py`. Task names and JSON field names
match the pinned source; Python function names use snake_case.

## Environment

| Variable | Requirement |
| --- | --- |
| `DD_API_KEY` | Required for all API calls. |
| `DD_APP_KEY` | Required for all API calls, including event intake. |
| `DD_SITE` | Optional; datadoghq.com by default; choose the account region. |

## Behavior and limits

Create-incident, create-todo, schedule-downtime, and event-ingestion tasks disable retries. Cancellation treats 404 as success. Recovery polling distinguishes OK, pending alert states, and Unknown. Incident/todo permissions, the event-intake host, regional routing, and terminal-state behavior need live checks.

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

`render_lab_tasks_datadog.webhooks.datadog_shared_secret_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `DATADOG_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.

## Installation

```sh
pip install render-lab-tasks-datadog
```
