# ADR-0011: Media validation and database adapters

Status: Accepted

## Context

Batch four introduces shared media handoffs and connection-oriented database
clients. Python must retain JSON DTOs and one durable retry owner without
leaking SDK objects, credentials, or malformed inline media across task boundaries.

## Decision

Port media-contract as a registration-free supporting distribution. Preserve
its HTTPS sources, signed PUT destinations, 1 MiB inline cap, and 100 MiB default
transfer cap. Reject malformed base64 strictly and redact invalid source URLs
as well as destination URLs in errors. TypeScript's permissive Buffer decoder
and source-URL error text are intentionally not reproduced.

Use redis-py's async client with zero transport retries and a connection lifetime
bounded to one raw invocation. Preserve TypeScript's command ordering, atomic
compare-and-delete unlock, and durable retry policy. Clients can be injected to
reuse connections. Non-idempotent increments/appends and the separate append/TTL
commands retain their source replay limitations.

## Consequences

Valid JSON media and Redis task results retain the source contract. Invalid
base64 fails earlier in Python. Live driver connectivity, concurrent locks,
expiry, and failure recovery remain unverified until tested with real resources.
The Python adapter uses [redis-py's async API](https://redis.readthedocs.io/en/stable/connections.html).
