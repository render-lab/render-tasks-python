# Slack approval flow

Run in the repository workspace with Python 3.12+, Render SDK 1.14+ and CLI 2.43. Set `SLACK_BOT_TOKEN` to a bot token with `chat:write` and `reactions:read` and invite the bot to the channel. The flow opens a Slack thread, sleeps ten seconds between reaction checks, and posts an acknowledgment when it sees the requested emoji. After 360 sleeps and a final check it returns `approved: false`.

```sh
uv sync --all-packages --locked
render workflows dev -- uv run python -m examples.approval_flow.main
# In another terminal
render workflows start approval.waitForApproval --local --input='[{"channel":"C0123","text":"Deploy?"}]'
```

Pass `emoji` or set `APPROVAL_EMOJI` to override `white_check_mark`. The flow records the resolved configuration and thread reference before polling. On Render, start it with `render workflows flows runs start <workflow-slug>/approval.waitForApproval`. A stable `--idempotency-key` lets callers retry the same root submission. Child task retries retain their normal Slack delivery semantics.
