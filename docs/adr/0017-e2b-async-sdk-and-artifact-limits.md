# ADR-0017: E2B async SDK and artifact limits

Status: Accepted

## Context

E2B's sandbox execution and filesystem APIs use SDK-managed RPC. Reimplementing them
would duplicate protocol and lifecycle behavior. The Python SDK defaults to three
pre-connection retries and captures its setting at import. The pinned TS task trusts
file metadata even if the file changes during a read, and a per-cell minimum of one
byte can exceed the aggregate text-result budget.

## Decision

Use the pinned official async SDK, default E2B_CONNECTION_RETRIES to zero before
loading it, and reject an already-imported SDK whose retry configuration is nonzero.
Do not mutate cached transports. Preserve JSON fields, task names, lifecycle semantics,
and millisecond inputs while converting SDK timeout arguments to seconds.

Stream file reads under their actual byte budget using the same sandbox handle;
close on cancellation or overflow. Share the text-result budget across code cells,
returning empty bounded text if exhausted, and cap the complete code result at 4 MB.
Validate output limits before executing paid work. Reject nonfinite collection limits.

## Consequences

Applications importing E2B themselves must set the retry environment variable before
startup. SDK upgrades require retry/configuration and signature checks. Task parity
fixtures compare both outputs and SDK arguments; focused tests prove actual SDK retry
configuration and file growth behavior. Live sandbox execution remains separate.
