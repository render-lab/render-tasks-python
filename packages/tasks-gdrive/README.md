# render-lab-tasks-gdrive

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 10 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/gdrive/#verification)

**Before running these operations**

- `gdrive.share`, `gdrive.move`, `gdrive.delete` — Moving, sharing or deleting files can change access for others. Check the file ID, destination and permissions with a test folder.
- `gdrive.download`, `gdrive.export` — Use test files and restrict access to the destination. Downloaded files can contain private data.
<!-- verification:end -->

Python port of all 10 registered tasks in the pinned TypeScript pack at
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`. Python 3.12+.

Install this distribution and its dependencies:

```sh
pip install render-lab-tasks-gdrive
```

Import definitions from `render_lab_tasks_gdrive.tasks`; combine `app` objects
with `Workflows.from_workflows(...)`. JSON fields retain TS spelling; functions
use snake_case. Package root imports are inert.

## Tasks

| Registered name | Python export (also exposes `_impl`) |
| --- | --- |
| `gdrive.copy` | `copy` |
| `gdrive.createFolder` | `create_folder` |
| `gdrive.delete` | `delete` |
| `gdrive.download` | `download` |
| `gdrive.export` | `export` |
| `gdrive.getFile` | `get_file` |
| `gdrive.move` | `move` |
| `gdrive.search` | `search` |
| `gdrive.share` | `share` |
| `gdrive.upload` | `upload` |

## Dependencies and retries

Raw implementations accept context first and keyword-only `deps`. The `.client`
module exports typed `Port`, `Deps`, and `Client` classes. Inject a fake port, or
pass a caller-owned `httpx.AsyncClient` to `Client`. Default dependencies close
their client after one operation. Credentials resolve at first use. Transport
retries are disabled; `retry.py` owns durable policies. DTO types are in `.types`.
Requires core >=0.1.1.

## Environment

| Variable | Contract |
| --- | --- |
| `GOOGLE_ACCESS_TOKEN` | Optional pre-issued token; takes precedence. |
| `GOOGLE_CLIENT_ID` | Required with secret and refresh token when no access token is supplied. |
| `GOOGLE_CLIENT_SECRET` | OAuth client secret for refresh. |
| `GOOGLE_REFRESH_TOKEN` | Refresh token granted the scopes for the operations you use. |

## Verification and limitations

Google Drive v3 supports text uploads/downloads and exports through this surface.
Python caps inline text at 1 MiB and rejects malformed MIME headers or multipart
boundary collisions. Search returns one page. Upload/createFolder/copy retain the
TS three-retry policy and may duplicate a resource after an ambiguous response.
Sharing changes permissions; test against a dedicated folder and account.

Shared fixtures execute the actual pinned TS implementations and compare Python
outputs and requests. Sanity's SDK calls are translated into separately asserted
REST requests. These are hermetic checks, not real account or hosted verification.
See [the testing backlog](https://github.com/render-lab/render-tasks-python/issues/1)
and the root verification tracker. Licensed under MIT.
