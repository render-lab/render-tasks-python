# Render Tasks for Python

[Python quickstart](https://render-tasks-website.onrender.com/python/) · [Task catalog](https://render-tasks-website.onrender.com/tasks/) · **[TypeScript repository](https://github.com/render-lab/render-tasks)**

Namespaced durable tasks that Python Render Workflows can install and compose.

**Experimental.** The source checkout now implements all **520 registered tasks**
across **47 task packs and four supporting packages**, plus all **23 vendor webhook
adapters** in the pinned TypeScript reference. See the [package inventory](docs/package-inventory.md).

All 51 distributions are available on PyPI. Install the packs your workflow uses and the current application SDK:
```sh
pip install 'render>=1.14,<2' render-lab-tasks-github render-lab-tasks-slack
```

[Package inventory](docs/package-inventory.md) · [Task-by-task parity](parity.json)

The [Slack approval flow](examples/approval_flow/README.md) shows how to resume an approval after a durable sleep. It requires SDK 1.14 or later.

<!-- verification:start -->
## Python verification

Hosted verified means every operation passed on Render with a real service. Partially verified means some live checks passed. Unit tested means no live check is recorded. Results may come from earlier versions.

| Coverage | Packs |
| --- | --- |
| Hosted verified (10) | [exa](packages/tasks-exa/README.md), [github](packages/tasks-github/README.md), [gmail](packages/tasks-gmail/README.md), [http](packages/tasks-http/README.md), [llm](packages/tasks-llm/README.md), [notion](packages/tasks-notion/README.md), [render-kv](packages/tasks-render-kv/README.md), [render-postgres](packages/tasks-render-postgres/README.md), [render](packages/tasks-render/README.md), [slack](packages/tasks-slack/README.md) |
| Partially verified (1) | [sanity](packages/tasks-sanity/README.md) |
| Unit tested (36) | [agent](packages/tasks-agent/README.md), [braintrust](packages/tasks-braintrust/README.md), [browserbase](packages/tasks-browserbase/README.md), [cloudflare](packages/tasks-cloudflare/README.md), [cloudinary](packages/tasks-cloudinary/README.md), [contentful](packages/tasks-contentful/README.md), [datadog](packages/tasks-datadog/README.md), [discord](packages/tasks-discord/README.md), [e2b](packages/tasks-e2b/README.md), [elevenlabs](packages/tasks-elevenlabs/README.md), [figma](packages/tasks-figma/README.md), [firecrawl](packages/tasks-firecrawl/README.md), [gcal](packages/tasks-gcal/README.md), [gdrive](packages/tasks-gdrive/README.md), [gitlab](packages/tasks-gitlab/README.md), [hubspot](packages/tasks-hubspot/README.md), [intercom](packages/tasks-intercom/README.md), [jira](packages/tasks-jira/README.md), [langsmith](packages/tasks-langsmith/README.md), [launchdarkly](packages/tasks-launchdarkly/README.md), [linear](packages/tasks-linear/README.md), [pagerduty](packages/tasks-pagerduty/README.md), [pinecone](packages/tasks-pinecone/README.md), [posthog](packages/tasks-posthog/README.md), [replicate](packages/tasks-replicate/README.md), [resend](packages/tasks-resend/README.md), [salesforce](packages/tasks-salesforce/README.md), [scrape](packages/tasks-scrape/README.md), [sentry](packages/tasks-sentry/README.md), [shopify](packages/tasks-shopify/README.md), [snowflake](packages/tasks-snowflake/README.md), [strapi](packages/tasks-strapi/README.md), [stripe](packages/tasks-stripe/README.md), [twilio](packages/tasks-twilio/README.md), [workos](packages/tasks-workos/README.md), [zendesk](packages/tasks-zendesk/README.md) |

[Compare both languages and review connection limits](https://render-tasks-website.onrender.com/status/#verification)
<!-- verification:end -->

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

## Task coverage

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
