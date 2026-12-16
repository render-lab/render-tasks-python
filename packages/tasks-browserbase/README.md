# render-lab-tasks-browserbase

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 12 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/browserbase/#verification)

**Before running these operations**

- `browserbase.createSession`, `browserbase.runActions`, `browserbase.uploadFiles`, `browserbase.getSessionReplay` — Browser actions can submit forms and expose session data. Use a test account and keep credentials out of recordings.
- `browserbase.deleteContext` — Deleting a context can discard saved browser state. Check the context ID and use a disposable context.
<!-- verification:end -->

Twelve Browserbase tasks for contexts, sessions, browser actions and artifacts.
Use `render_lab_tasks_browserbase.tasks` for the wrapped tasks and injectable raw
implementations. The package root is inert; all boundaries use JSON DTOs.

## Environment

`BROWSERBASE_API_KEY` is required lazily on first use. `BROWSERBASE_PROJECT_ID` is
an optional default project; create calls can supply `projectId` explicitly.

## Behavior

Session creation finds a matching idempotency key before creating a paid session.
Browser actions reconnect through Playwright CDP and always close their local
connection. No local browser installation is required. Closing a session is an
explicit operation. Each HTTP operation makes one attempt; durable retries own retry timing.

Screenshots, uploads, downloads and log output enforce byte budgets. Downloads
read ZIP metadata without extracting files onto disk. The compressed archive has
a 100 MiB transfer cap, and file content is read only up to its requested bound.
Python applies the declared action timeout and keeps the total log text within its
budget; these correct omissions in the pinned TS implementation. See ADR-0014.
Live verification is pending credentials and a disposable Browserbase project.

## Installation

```sh
pip install render-lab-tasks-browserbase
```
