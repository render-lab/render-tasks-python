# ADR-0020: Registration-free Python trigger runtime

Status: Accepted

## Context

The TS trigger package uses Hono and Node's server runner. Python needs an HTTP
entry point with the same authentication, bounded-body, dispatch, and webhook
contracts without registering task packs in the trigger process.

## Decision

Expose a small ASGI application and an optional convenience Uvicorn runner.
Use Render 1.0.1's public `task_run_events` iterator for bounded waits; close the
iterator on every exit and close owned SDK clients. Injected clients remain
caller-owned. No retry loop surrounds dispatch or SSE consumption.

Vendor webhook modules import only pure signature helpers and trigger contracts.
They depend on the trigger distribution for its runtime Adapter value, while
all task package roots remain inert. Credentials are read inside verification.

Preserve the TS trigger's JSON-body contract. Twilio form signature verification
is available independently; mounting form payloads requires a custom endpoint.
Track that upstream limitation rather than silently changing the shared contract.

## Consequences

The app can run with any ASGI server. Uvicorn's convenience function blocks until
shutdown, unlike Node's server starter. Body limits and stream cancellation are
covered with hermetic tests. No live deployment is implied by those checks.
