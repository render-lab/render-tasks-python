# Incident response

Compose Sentry errors into Jira issues, PagerDuty alerts, and Discord messages.
The workflow defaults to `dryRun=true`, which only reads Sentry. The test suite
uses injected boundaries; no live endpoint has been verified for this example.

From the repository:

```sh
uv sync --all-packages --locked
render workflows dev --env-file .env.local -- uv run python -m examples.incident_response.main
```

Use an ignored `.env.local` following `.env.example`. A zero-network smoke run:

```sh
render workflows tasks runs start incidents.routeErrors --local \
  --input='[{"sentryProject":"app","limit":0}]'
```

To read candidates, set `SENTRY_AUTH_TOKEN` and `SENTRY_ORG` and increase `limit`
(up to 100, default 5). An input with `dryRun=false` also requires `jiraProjectKey`
and `discordChannelId`, plus Jira, PagerDuty Events, and Discord credentials.
It creates real issues/alerts/messages. Test live writes only with authorization.

Every operation is a separate `ctx.run` child. PagerDuty uses the Sentry issue ID
as a dedup key; Jira creation and Discord posting do not have application-level
deduplication. Do not assume exactly-once writes across retries or repeated parent
runs. Supporting webhook adapters and schedules are separate future work.
