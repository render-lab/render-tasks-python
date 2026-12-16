# render-lab-tasks-render

Sixteen Render control-plane tasks for services, deploys, Postgres, Key Value,
projects, and diagnostics. Import `render_lab_tasks_render.tasks` to register;
every operation also exports injectable async `*_impl(ctx, input, *, deps=...)`.

`RENDER_API_KEY` is read lazily. Provision/create operations accept `ownerId` or
use `RENDER_OWNER_ID`. Pass explicit ownerId for name-based lookup scoping and
`environmentId` for project placement. Names are not a concurrency-safe unique
key: simultaneous creators or matches beyond the first 20 results need care.

`render.provisionService` invokes `render.ensureService` once. When creation
returns no deploy ID, `render.awaitInitialDeployId` reads that service's deploys
once per attempt, retrying every 15 seconds for up to 20 minutes. The parent
passes the returned ID to `render.awaitDeploy`, which polls only that deploy.
A terminal deploy failure returns `live: false` so the caller can decide how to recover.

Service reconciliation checks managed serviceDetails fields. Environment-only,
repository, or branch drift does not trigger reconciliation, matching TS. Native
build and start commands use `envSpecificDetails`. Omit a command to keep its
existing value during reconciliation. Static sites use a top-level build command
within `serviceDetails`. Image sources exclude the repository.

Python uses durable retries only; the source's in-process 429/5xx exception is
not reproduced. This matches the Python repository's single retry owner rule.
Diagnostics actually clips UTF-8 log message bytes to maxBytes rather than the
source's ineffective drop-one-line heuristic. These deviations and required live
checks are recorded in ADR-0013 and the shared testing backlog.

No resources are created by importing the package. Live control-plane writes,
project placement, quota handling, and durable checkpoint replay remain unverified.
Any new hosted test services must belong to taskpack-test/testing.

`Deps.ensure_service` can inject the provisioning creation collaborator. If omitted
on custom dependencies, the injected port handles creation. Default wrapped calls
dispatch `render.ensureService` through `ctx.run`.

## Installation

```sh
pip install render-lab-tasks-render
```

## Uncertain delivery

`render.triggerDeploy` runs with automatic task retries disabled.
A timeout can occur after the provider accepts a write. Check the destination
before retrying manually or replaying a parent workflow.
