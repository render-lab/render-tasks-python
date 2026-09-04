# ADR-0015: Cloudinary async transfers and signing

Status: Accepted

## Context

Cloudinary's Python SDK uses synchronous HTTP and module-global transport/config.
Its large-upload path can retry authentication using a global refresh callback.
The pinned TS adapter resolves on every chunk callback, including intermediate
responses, rather than explicitly waiting for the final upload result.

## Decision

Use an async REST adapter with one HTTP attempt, per-call credentials, and the
Cloudinary upload signature/form encoding checked against the pinned TS SDK.
Keep public JSON contracts and convergence behavior. Regular URL uploads buffer
only within their source budget; large uploads use a shared upload ID and content
ranges and return the final response. Invalid byte limits fail before transfer.

## Consequences

No vendor SDK or blocking thread pool is required at runtime. HTTP fixtures execute
the actual TS SDK with intercepted transport, including signatures, multipart form
fields, and Admin API bodies. Separate tests cover stream bounds and chunk ranges.
A canceled or interrupted upload may leave incomplete vendor-side chunks; durable
retry uses a new upload ID and rechecks the deterministic asset public ID.
