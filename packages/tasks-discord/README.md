# render-lab-tasks-discord

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 8 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/discord/#verification)

**Before running these operations**

- `discord.createThread`, `discord.createWebhookMessage`, `discord.editMessage`, `discord.postMessage` — Messages can ping real users. Use a private test channel and check mentions before posting.
<!-- verification:end -->

Python port of all 8 registered tasks in the pinned TypeScript pack at
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`. Python 3.12+.

From the repository, install this pack and its supporting core together:

```sh
pip install render-lab-tasks-discord
```

Import task definitions from `render_lab_tasks_discord.tasks`. Combine its `app` with
other pack apps using `Workflows.from_workflows(...)` and call tasks with
`await ctx.run(task, input)`. Package roots do not register tasks. JSON fields
retain the TS spelling; Python functions use snake_case.

## Tasks

| Registered name | Python export (also exposes `_impl`) |
| --- | --- |
| `discord.addReaction` | `add_reaction` |
| `discord.awaitButton` | `await_button` |
| `discord.awaitReaction` | `await_reaction` |
| `discord.createThread` | `create_thread` |
| `discord.createWebhookMessage` | `create_webhook_message` |
| `discord.editMessage` | `edit_message` |
| `discord.listMessages` | `list_messages` |
| `discord.postMessage` | `post_message` |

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
| `DISCORD_BOT_TOKEN` | Required for bot REST tasks. Webhook URLs carry their own credentials; awaitButton uses an injected interaction store. |

## Verification and limitations

awaitButton requires Deps(interactions=...) with an async find_click(message_id, custom_id) implementation. Discord REST cannot recover past button interactions. The default wrapper fails clearly until re-registered with an interaction store. Button/reaction waits check once per durable attempt, every 10 seconds for 360 retries. Empty components clear components. Webhook calls never carry the bot token.

Shared JSON fixtures compare the Python task output with the actual pinned TS
implementation. REST fixtures also compare HTTP requests; HubSpot and Linear
fixtures compare source SDK arguments with HTTP payloads/GraphQL variables.
No live vendor calls were made for this batch. Registered-task parity does not
claim live readiness or all supporting TS exports. See the root verification
tracker and docs/porting-batches.md. Licensed under MIT.
