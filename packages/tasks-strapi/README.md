# render-lab-tasks-strapi

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 8 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/strapi/#verification)

**Before running these operations**

- `strapi.create`, `strapi.delete`, `strapi.deleteMedia`, `strapi.update`, `strapi.upload` — Content changes can affect a live site. Test in a separate environment and back up media before deleting it.
<!-- verification:end -->

Python port of all 8 registered tasks in the pinned TypeScript pack at
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`. Python 3.12+.

Install this distribution and its dependencies:

```sh
pip install render-lab-tasks-strapi
```

Import definitions from `render_lab_tasks_strapi.tasks`; combine `app` objects
with `Workflows.from_workflows(...)`. JSON fields retain TS spelling; functions
use snake_case. Package root imports are inert.

## Tasks

| Registered name | Python export (also exposes `_impl`) |
| --- | --- |
| `strapi.create` | `create` |
| `strapi.delete` | `delete` |
| `strapi.deleteMedia` | `delete_media` |
| `strapi.find` | `find` |
| `strapi.findMedia` | `find_media` |
| `strapi.findOne` | `find_one` |
| `strapi.update` | `update` |
| `strapi.upload` | `upload` |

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
| `STRAPI_URL` | Required instance URL. |
| `STRAPI_API_TOKEN` | Required API token. |

## Verification and limitations

Targets Strapi v5 documentId routes. Nested query objects use bracket notation;
unknown document fields are retained. Create disables retries; upload retains
three retries and may duplicate media after an ambiguous response. Upload accepts
at most 2 MiB decoded base64 and optional ref metadata. Collection/read results at
or above 4 MiB are rejected. No automatic pagination or Strapi v4 shape conversion.

Shared fixtures execute the actual pinned TS implementations and compare Python
outputs and requests. Sanity's SDK calls are translated into separately asserted
REST requests. These are hermetic checks, not real account or hosted verification.
See [the testing backlog](https://github.com/render-lab/render-tasks-python/issues/1)
and the root verification tracker. Licensed under MIT.

## Webhook adapter

`render_lab_tasks_strapi.webhooks.strapi_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `STRAPI_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.
