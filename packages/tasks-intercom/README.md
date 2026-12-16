# render-lab-tasks-intercom

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 10 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/intercom/#verification)

**Before running these operations**

- `intercom.reply`, `intercom.closeConversation`, `intercom.updateContact`, `intercom.createTicket` — Replies can reach customers and changes can trigger automations. Use a test contact and check the conversation ID.
<!-- verification:end -->

Python port of all 10 registered tasks in the pinned TypeScript pack at
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`. Python 3.12+.

From the repository, install this pack and its supporting core together:

```sh
pip install render-lab-tasks-intercom
```

Import task definitions from `render_lab_tasks_intercom.tasks`. Combine its `app` with
other pack apps using `Workflows.from_workflows(...)` and call tasks with
`await ctx.run(task, input)`. Package roots do not register tasks. JSON fields
retain the TS spelling; Python functions use snake_case.

## Tasks

| Registered name | Python export (also exposes `_impl`) |
| --- | --- |
| `intercom.addNote` | `add_note` |
| `intercom.assignConversation` | `assign_conversation` |
| `intercom.closeConversation` | `close_conversation` |
| `intercom.createTicket` | `create_ticket` |
| `intercom.getContact` | `get_contact` |
| `intercom.getConversation` | `get_conversation` |
| `intercom.reply` | `reply` |
| `intercom.searchConversations` | `search_conversations` |
| `intercom.tagUser` | `tag_user` |
| `intercom.updateContact` | `update_contact` |

## Dependencies and retries

Raw implementations accept context first and keyword-only `deps`. The `.client`
module exports typed `Port`, `Deps`, and `Client` classes (also vendor-named aliases).
Inject a fake port, or pass a caller-owned `httpx.AsyncClient` to `Client` for custom
transport/configuration. Default dependencies close their HTTP clients after the
operation. Credentials resolve at first use. HTTP and SDK retries are disabled;
`retry.py` owns durable retry settings. DTO types live in `.types`.

## Environment

| Variable | Contract |
| --- | --- |
| `INTERCOM_ACCESS_TOKEN` | Required on API calls. |

## Verification and limitations

The reply and ticket payloads preserve the pinned TS surface. The limited ticket DTO does not expose ticket type configuration; reply does not expose adminId (addNote does). Validate these inherited limitations against your Intercom account before live use.

Shared JSON fixtures compare the Python task output with the actual pinned TS
implementation. REST fixtures also compare HTTP requests; HubSpot and Linear
fixtures compare source SDK arguments with HTTP payloads/GraphQL variables.
No live vendor calls were made for this batch. Registered-task parity does not
claim live readiness or all supporting TS exports. See the root verification
tracker and docs/porting-batches.md. Licensed under MIT.

## Webhook adapter

`render_lab_tasks_intercom.webhooks.intercom_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `INTERCOM_CLIENT_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.
