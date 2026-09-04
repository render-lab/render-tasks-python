# Render Tasks for Python

Namespaced durable tasks that Python Render Workflows can install and compose.
The Python sister repository of [Render Tasks](https://github.com/render-lab/render-tasks).

**Experimental.** The source checkout now implements all **518 registered tasks**
across **47 task packs and four supporting packages**, plus all **23 vendor webhook
adapters** in the pinned TypeScript reference. See the [package inventory](docs/package-inventory.md).

The published GitHub, Slack, and LLM **0.1.0** releases contain only the original
starter subsets. Their expanded source versions are **0.1.1**, unreleased.
Use the workspace instructions below for the complete port. The following
command installs the previously published starter subsets only:

```sh
pip install render-lab-tasks-github==0.1.0 render-lab-tasks-slack==0.1.0 render-lab-tasks-llm==0.1.0
```

See [proposal.md](proposal.md) for scope, [the ADRs](docs/adr/README.md) for
design decisions, and [verification](docs/verification-tracker.md) for evidence.

## Previously published starter surface

| Distribution | Tasks | Documentation |
| --- | --- | --- |
| render-lab-tasks-github | github.listNewIssues, github.applyLabels | [GitHub pack](packages/tasks-github/README.md) |
| render-lab-tasks-slack | slack.postMessage | [Slack pack](packages/tasks-slack/README.md) |
| render-lab-tasks-llm | llm.classify, llm.summarize | [LLM pack](packages/tasks-llm/README.md) |
| render-lab-tasks-core | HTTP/polling helpers; no registered tasks | [Core library](packages/tasks-core/README.md) |

These are starter subsets, not complete ports of the TypeScript packs.
[parity.json](parity.json) tracks all 51 baseline packages and 518 tasks.

## Batch 1 ports (unpublished)

Cloudflare, Discord, Figma, GitLab, HubSpot, Intercom, Jira, Linear, PagerDuty,
and Sentry now implement all 93 registered tasks from their pinned TS packs.
The supporting HTTP/polling core subset is published at 0.1.0. The ten vendor
packs are not yet on PyPI; install those from the workspace. GitHub, Slack, and LLM above remain
published starter subsets. Batch 1 brought the total to 98 implemented tasks.

See [the batch plan](docs/porting-batches.md), each package README for credentials
and inherited limitations, and [incident response](examples/incident_response/README.md)
for a four-pack composition. [Live verification setup](docs/live-verification.md)
tracks the required credentials and shared Render-DX test project.

## Batch 2 ports (unpublished)

HTTP, scrape, Contentful, Google Calendar, Google Drive, Gmail, Resend, Salesforce,
Sanity, and Strapi add 99 tasks, bringing the batch-2 total to **197 of 518** across 23 task
packages plus core. Core 0.1.1 adds OAuth and byte budgets and is unreleased; 0.1.0
remains the published core version. Install this batch from the workspace.

[Meeting preparation](examples/meeting_prep/README.md) composes Calendar, Drive,
and Gmail with a dry-run default. All new vendor calls and hosted execution remain
in the [live-testing backlog](https://github.com/render-lab/render-tasks-python/issues/1).

## Batch 3 ports (unpublished)

Braintrust, Datadog, Exa, Firecrawl, LangSmith, LaunchDarkly, PostHog, WorkOS,
Zendesk, and Shopify add 119 tasks. Batch three brought the repository to **316 of 518**
registered tasks across 33 task packs plus core. These ten packs require core
0.1.1 and are installed from the workspace pending release verification.

[Release check](examples/release_check/README.md) composes two evaluation gates
and a flag-state read. Contract tests cover all new tasks; live credentials,
permissions, API compatibility, and hosted durability remain in the backlog.

## Develop

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/). For local task runs,
install the [Render CLI](https://render.com/docs/cli).

```sh
uv sync --all-packages --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run python scripts/check_wheels.py
```

Unit and composition tests block network sockets and clear vendor credentials.
The wheel check builds both sdists and wheels, installs each pack in a separate
temporary environment, checks dependencies and typing metadata, then installs
and composes all packs together. It may download build/runtime dependencies.

## Run the example

```sh
render workflows dev -- uv run python -m examples.issue_digest.main
```

In another terminal, list tasks and start the workflow:

```sh
render workflows tasks list --local
render workflows tasks runs start example.issueDigest --local \
  --input='[{"repo":"render-oss/sdk","limit":5}]'
```

See [issue-digest](examples/issue_digest/README.md) for credentials, a zero-network
smoke run, and delivery behavior. GitHub reads can work without a token; Slack
falls back to console unless configured. Set up credentials only for calls you
intend to perform.

## Issue triage with an LLM

[Issue triage](examples/issue_triage/README.md) reads GitHub issues, classifies
them in parallel, optionally applies labels, and summarizes a Slack digest.
It defaults to dry-run mode. Configure an LLM provider key in an ignored
`.env.local`, then run:

```sh
render workflows dev --env-file .env.local -- uv run python -m examples.issue_triage.main
```

```sh
render workflows tasks runs start triage.runTriage --local \
  --input='[{"repo":"microsoft/vscode","maxIssues":1,"model":"openai/gpt-4o-mini","dryRun":true}]'
```

Dry-run skips label writes but still calls the LLM and delivers Slack messages
if Slack credentials are configured. Leave Slack credentials unset for console
output. See [verification](docs/verification-tracker.md) for the tested surfaces.

## Package conventions

Import definitions from `render_lab_tasks_github.tasks` or
`render_lab_tasks_slack.tasks` or `render_lab_tasks_llm.tasks`; combine their `app` objects using
`Workflows.from_workflows(...)`. Call tasks with `await ctx.run(task, input)`.
Package roots are inert. Each operation also exports `*_impl` with typed,
injectable dependencies for tests and custom wrappers. Task names and JSON keys
match the TS reference; Python symbols use snake_case.

Commits use small logical changes without co-author trailers. Packaging and
publishing guidance is in [docs/publishing.md](docs/publishing.md).

## GitHub Actions

[CI](.github/workflows/ci.yml) checks Python 3.12, 3.13, and 3.14 on every push
and pull request: lint, formatting, types, hermetic tests, and isolated package
installs. See [Actions](https://github.com/render-lab/render-tasks-python/actions)
for current results.

Licensed under [MIT](LICENSE), matching the TypeScript publishing plan.

## Full port in source (unpublished)

All five planned batches are implemented, including the remaining GitHub, Slack,
and LLM tasks. Core, media-contract, triggers, and test-utils are also available.
[The batch log](docs/porting-batches.md) records the sequence; [parity.json](parity.json)
is the task-by-task inventory.

The trigger package provides bounded HTTP dispatch and cron entry points.
Vendor `.webhooks` modules verify signatures without importing the task registry.
Agent composes durable decisions and injected tool bindings using `ctx.run`.

[Data health](examples/data_health/README.md), [meeting preparation](examples/meeting_prep/README.md),
[release check](examples/release_check/README.md), and [issue triage](examples/issue_triage/README.md)
provide composition examples. Follow their README instructions for configuration.

Implementation and hermetic tests do not establish live vendor compatibility,
permissions, delivery, or durable replay. Those checks remain in
[Python issue #1](https://github.com/render-lab/render-tasks-python/issues/1) and
[TS issue #26](https://github.com/render-lab/render-tasks/issues/26).
No additional packages have been published as part of completing the port.
