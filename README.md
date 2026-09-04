# Render Tasks for Python

Namespaced durable tasks that Python Render Workflows can install and compose.
The Python sister repository of [Render Tasks](https://github.com/render-lab/render-tasks).

**Experimental.** Full package coverage is the destination; the first milestone
is independently installable GitHub and Slack packs composing in one workflow.
Packages are not yet published to PyPI.

See [proposal.md](proposal.md) for scope, [the ADRs](docs/adr/README.md) for
design decisions, and [verification](docs/verification-tracker.md) for evidence.

## Available now

| Distribution | Tasks | Documentation |
| --- | --- | --- |
| render-lab-tasks-github | github.listNewIssues, github.applyLabels | [GitHub pack](packages/tasks-github/README.md) |
| render-lab-tasks-slack | slack.postMessage | [Slack pack](packages/tasks-slack/README.md) |

These are starter subsets, not complete ports of either TypeScript pack.
[parity.json](parity.json) tracks all 51 baseline packages and 518 tasks.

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
and composes both together. It may download build/runtime dependencies.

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

## Package conventions

Import definitions from `render_lab_tasks_github.tasks` or
`render_lab_tasks_slack.tasks`; combine their `app` objects using
`Workflows.from_workflows(...)`. Call tasks with `await ctx.run(task, input)`.
Package roots are inert. Each operation also exports `*_impl` with typed,
injectable dependencies for tests and custom wrappers. Task names and JSON keys
match the TS reference; Python symbols use snake_case.

Commits use small logical changes without co-author trailers. Packaging and
publishing guidance is in [docs/publishing.md](docs/publishing.md).

## GitHub Actions setup

[ci/python-checks.yml](ci/python-checks.yml) contains the ready-to-use check
workflow for Python 3.12, 3.13, and 3.14. It is stored as a template because the
GitHub login used to create this repo lacked the OAuth `workflow` scope.
After authenticating with workflow-write permission, move it to
`.github/workflows/ci.yml` and push to activate CI. The checks have passed locally
on Python 3.12; GitHub-hosted matrix runs are not yet verified.
