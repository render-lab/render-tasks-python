# render-lab-tasks-sanity

<!-- verification:start -->
> **Experimental · Partially verified · Python**
> 3/10 operations passed live checks, 3 on Render. Latest 2026-12-14. Results may predate this release.
> Hosted checks used unpublished drafts. Verify your dataset permissions before editing published content.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/sanity/#verification)

**Before running these operations**

- `sanity.createDocument`, `sanity.deleteAsset`, `sanity.deleteByQuery`, `sanity.deleteDocument`, `sanity.mutate`, `sanity.patchDocument` — Mutations can affect published content. Use a test dataset and preview matching document IDs before deleting or updating data.
<!-- verification:end -->

Python port of all 10 registered tasks in the pinned TypeScript pack at
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`. Python 3.12+.

Install this distribution and its dependencies:

```sh
pip install render-lab-tasks-sanity
```

Import definitions from `render_lab_tasks_sanity.tasks`; combine `app` objects
with `Workflows.from_workflows(...)`. JSON fields retain TS spelling; functions
use snake_case. Package root imports are inert.

## Tasks

| Registered name | Python export (also exposes `_impl`) |
| --- | --- |
| `sanity.createDocument` | `create_document` |
| `sanity.deleteAsset` | `delete_asset` |
| `sanity.deleteByQuery` | `delete_by_query` |
| `sanity.deleteDocument` | `delete_document` |
| `sanity.getDocument` | `get_document` |
| `sanity.getDocuments` | `get_documents` |
| `sanity.mutate` | `mutate` |
| `sanity.patchDocument` | `patch_document` |
| `sanity.query` | `query` |
| `sanity.uploadAsset` | `upload_asset` |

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
| `SANITY_PROJECT_ID` | Required project. |
| `SANITY_DATASET` | Required dataset. |
| `SANITY_API_TOKEN` | Required for all API operations. |
| `SANITY_API_VERSION` | Optional version; defaults to `v2025-02-19`. |

## Verification and limitations

The Python adapter translates the TS @sanity/client seam into direct HTTP with
CDN disabled and API version v2025-02-19 by default. Documents preserve arbitrary
JSON fields. Multi-get preserves input order/null slots, caps IDs at 1,000, and
rejects results at or above 4 MiB; query has the same byte ceiling. Uploads accept
at most 2 MiB of decoded base64. Python forwards ifRevisionId as the API's
ifRevisionID patch guard. Mutations retain TS retries; increment and arbitrary
mutation batches may be applied more than once after ambiguous failures. Live
revision-conflict and duplicate-write verification are still required.

Shared fixtures execute the actual pinned TS implementations and compare Python
outputs and requests. Sanity's SDK calls are translated into separately asserted
REST requests. These are hermetic checks, not real account or hosted verification.
See [the testing backlog](https://github.com/render-lab/render-tasks-python/issues/1)
and the root verification tracker. Licensed under MIT.

## Webhook adapter

`render_lab_tasks_sanity.webhooks.sanity_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `SANITY_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.
