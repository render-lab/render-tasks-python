# Issue triage

An example workflow, not another task pack or repository-maintenance service.
Port of the TypeScript `triage.runTriage` example: list GitHub issues, classify
each through durable LLM child runs, optionally apply labels, summarize, and
deliver a Slack digest. Input/output names match the TS example.

## Local run

From the repository root, install the packs and configure a provider key in an
ignored env file. The provided .env.example documents all variables; do not
overwrite an existing local key file when copying configuration.

```sh
uv sync --all-packages --locked
render workflows dev --env-file .env.local -- \
  uv run python -m examples.issue_triage.main
```

In another terminal:

```sh
render workflows tasks list --local
render workflows tasks runs start triage.runTriage --local \
  --input='[{"repo":"render-oss/sdk","maxIssues":2,"model":"openai/gpt-4o-mini","dryRun":true}]'
```

Use `render workflows tasks runs show <run-id> --local -o json` to inspect the
result. A zero-issue run (`maxIssues: 0`) needs no provider key, but it does not
verify classification or summarization.

**Dry run skips GitHub label writes. It still calls the LLM and posts a digest
if Slack credentials are configured.** Leave Slack credentials unset for console
delivery. A bot token plus channel uses the Web API; otherwise a webhook is used.
The default Slack channel is `#triage`, matching TypeScript.

## Input and defaults

Per-run input wins over environment, then defaults. Null uses the fallback;
explicit zero counts and an empty label list are preserved.

| Input | Environment fallback | Default |
| --- | --- | --- |
| repo | TRIAGE_REPO | Required |
| sinceISO | TRIAGE_SINCE | Unset |
| labels | None | bug, enhancement, documentation, question, needs-triage |
| maxLabelsPerIssue | TRIAGE_MAX_LABELS | 3 |
| maxIssues | TRIAGE_MAX_ISSUES | 20 |
| dryRun | DRY_RUN | true; only env value `false` disables it |
| slackChannel | SLACK_CHANNEL | #triage |
| model | LLM_MODEL | LLM pack default |

Returns `repo`, `issuesProcessed`, `dryRun`, `labelsApplied`, `digestDelivered`,
and `perIssue` (number, title, labels). Labels are applied only when dryRun is
false, and empty label sets do not dispatch a writer. `labelsApplied` counts
requested labels after successful writes, matching TypeScript.

Python validates count inputs and boolean dryRun values before dispatching. Invalid
numeric environment strings fall back to defaults; fractional environment counts
are rejected before any task dispatch.

## Deploy on Render

Use this repository's root with runtime Python, build command
`pip install ./packages/tasks-github ./packages/tasks-slack ./packages/tasks-llm`,
and run command `python -m examples.issue_triage.main`. Configure the provider key,
LLM_MODEL, TRIAGE_REPO, and DRY_RUN=true in the workflow environment. No package
publication is required: Render builds the local distributions during deploy.

Manual invocation is enough for this milestone. Cron/webhook trigger servers,
production restart/replay verification, and completing the LLM catalog come later.

## Verified hosted workflow

`render-tasks-python-triage` in a Render test workspace runs this example in Oregon. Automatic
deploys are off and its default issue limit is one. Start a manual dry run with:

```sh
render workflows tasks runs start render-tasks-python-triage/triage.runTriage \
  --input='[{"repo":"microsoft/vscode","maxIssues":1,"model":"openai/gpt-4o-mini","dryRun":true}]'
```

This uses the configured OpenAI key and incurs provider usage. Slack credentials
are unset, so the digest goes to logs. See the
[verification tracker](../../docs/verification-tracker.md) for release and run IDs.
