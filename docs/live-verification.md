# Batch 1 live verification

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
