# Live verification

Start with one read per vendor. Keep credentials in the ignored `.env.local`,
not shell arguments or committed files. `scripts/verify_batch_live.py` reports
missing variable names by default; it makes no requests until `--run` is given.

```sh
uv run --env-file .env.local python scripts/verify_batch_live.py
uv run --env-file .env.local python scripts/verify_batch_live.py --pack jira --run
```

The script prints only status, result type/count, and HTTP status on failure.
It omits vendor records, input values, and full exception messages. Exit code 2
means a failed or blocked check. A successful empty read verifies connectivity,
authentication, request acceptance, and DTO serialization only. It does not
verify populated mappings, writes, every task in the pack, or durable execution.

| Pack | Read | Credentials and test target variables |
| --- | --- | --- |
| Cloudflare | listDnsRecords | CLOUDFLARE_API_TOKEN, CLOUDFLARE_ZONE_ID |
| Discord | listMessages | DISCORD_BOT_TOKEN, TASKPACK_DISCORD_CHANNEL |
| Figma | getFile | FIGMA_TOKEN, TASKPACK_FIGMA_FILE |
| GitLab | listMergeRequests | GITLAB_TOKEN, TASKPACK_GITLAB_PROJECT |
| HubSpot | searchContacts | HUBSPOT_ACCESS_TOKEN |
| Intercom | getContact | INTERCOM_ACCESS_TOKEN, TASKPACK_INTERCOM_CONTACT |
| Jira | jql | JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, TASKPACK_JIRA_JQL |
| Linear | listTeams | LINEAR_API_KEY |
| PagerDuty | listOnCall | PAGERDUTY_API_TOKEN |
| Sentry | listProjects | SENTRY_AUTH_TOKEN, SENTRY_ORG |

For Jira, set TASKPACK_JIRA_JQL to a bounded query such as `project = TEST`.
For Cloudflare Worker upload verification, also configure CLOUDFLARE_ACCOUNT_ID
and use a dedicated `taskpack-test-*` Worker name with Workers Scripts edit
permission. Worker uploads are a separate write check; this script cannot run
them. Likewise, any Jira writes must target a designated test project. Record
individual successful operations and resource/run IDs in verification-tracker.md;
do not mark a whole package verified after one read.

## GitHub App auth

`scripts/verify_github_app_live.py` checks GitHub App auth in `tasks-github`.
It uses the same rules as the batch script. It makes no requests without
`--run`, it makes no writes without `--write`, and it prints only statuses and
counts. It ignores `GITHUB_TOKEN`, so a pass proves that the app credentials
were used.

```sh
uv run --env-file .env.local python scripts/verify_github_app_live.py --run
uv run --env-file .env.local python scripts/verify_github_app_live.py --run --write
```

Set `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY`, `GITHUB_APP_INSTALLATION_ID`, and
`TASKPACK_GITHUB_REPO` (`owner/name`). The repository must be private, because
a public repository returns data without auth. `--write` also needs
`TASKPACK_GITHUB_ISSUE`, and it adds the `taskpack-test` label to that issue.
Give the app Metadata read, Contents read, and Issues read and write access, and
install it only on the test repository. After a write, confirm that the issue
events show the app's `[bot]` login as the actor.

## Render-DX grouping

All new hosted task-pack test services belong to the same project:

- Workspace: Render-DX (`tea-d4nln5a4d50c739mbaog`).
- Project: [taskpack-test](https://dashboard.render.com/project/prj-dadbu0qfngtc738ne7r0).
- Environment: `testing` (`evm-dadbu0qfngtc738ne7s0`).

Assign the environment at creation where supported. The Workflows CLI does not
expose an environment flag; use Render's add-resources-to-environment API after
creating the workflow, and verify its environment before starting test runs.
Keep automatic deploys off and do not add schedules for manual verification.
Only transfer the credentials each deployed test needs. Existing triage hosting
is separate; no new test service has been deployed for this batch yet.

Publish core before dependent packs. Keep the ten vendor packs unpublished while
current API corrections and live checks are pending.


## Batch 2 setup (all pending)

The script above currently covers batch one. Batch-two checks remain explicit
manual task runs after a test account is available; none have been run.

| Pack | Credentials / target | First live checks |
| --- | --- | --- |
| HTTP / scrape | Dedicated test URLs; auth headers only if needed | Redirects, content types, 429/5xx, pagination/crawl boundaries, valid/invalid signatures. |
| Google Calendar | GOOGLE_ACCESS_TOKEN or GOOGLE_CLIENT_ID + GOOGLE_CLIENT_SECRET + GOOGLE_REFRESH_TOKEN; optional GCAL_CALENDAR_ID | OAuth refresh and scopes, all-day events, free/busy, sandbox create/respond/update/delete. |
| Google Drive | Same Google OAuth credentials, sandbox folder | Search/get, text upload/export/download, move/copy/share/delete and permission cleanup. |
| Gmail | Same Google OAuth credentials, test mailbox + send-as alias | Read/MIME/threading, labels, draft/send/reply/forward/archive/trash; verify recipients and duplicate handling. |
| Contentful | CONTENTFUL_SPACE_ID, CONTENTFUL_CDA_TOKEN, CONTENTFUL_CMA_TOKEN; optional CONTENTFUL_ENVIRONMENT | CDA vs CMA reads; stale-version conflict; localized entry and asynchronous asset processing lifecycle. |
| Resend | RESEND_API_KEY, RESEND_WEBHOOK_SECRET; test domain/audience/recipients; injected inbox | Delivery status, actual signed events, reply correlation, contacts/broadcast lifecycle and replay protection. |
| Salesforce | SALESFORCE_INSTANCE_URL, SALESFORCE_ACCESS_TOKEN; sandbox objects | v67.0 access, CRUD/upsert, CSV ingest/query, terminal failure, result cursors, cancellation and orphan-job cleanup. |
| Sanity | SANITY_PROJECT_ID, SANITY_DATASET, SANITY_API_TOKEN; optional SANITY_API_VERSION | REST response parity, revision conflicts, GROQ params, document/null ordering, mutations and asset lifecycle. |
| Strapi | STRAPI_URL, STRAPI_API_TOKEN; sandbox v5 collection | Nested filters/population, documentId lifecycle, media upload/ref association/deletion. |

Track individual tasks in [issue #1](https://github.com/render-lab/render-tasks-python/issues/1).
Core 0.1.1 and all ten batch-two packs remain unpublished.

## Batch 4 database setup (all live checks pending)

The implemented portion of this batch is Render KV, Render Postgres, and
Snowflake. Use the [data health example](../examples/data_health/README.md) for
read-only connectivity probes after dedicated resources become available.
A successful probe does not verify writes, retries, or the full package.

| Pack | Required setup | Follow-up |
| --- | --- | --- |
| Render KV | REDIS_URL; disposable key prefix | Expiry, concurrent locks, stale unlock, failover, append/TTL partial failures |
| Render Postgres | DATABASE_URL; optional DATABASE_SSL | Native parameter types, rollback/cancellation, concurrent migrations, pgvector, TLS modes |
| Snowflake | SNOWFLAKE_ACCOUNT_URL, SNOWFLAKE_TOKEN; optional token type/database/schema/warehouse/role | UUID deduplication, sync/async lifecycle, wide values, partitions, cancellation, result byte limits |

Media-contract itself makes no network calls. Signed-PUT transfer checks belong
to the consuming packs when those ports are implemented. Per-task checklists and
cross-language differences are tracked in both linked repository issues.
