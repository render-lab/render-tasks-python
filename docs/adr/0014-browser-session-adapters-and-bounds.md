# ADR-0014: Browser sessions and bounded artifacts

Status: Accepted

## Context

Browserbase combines a REST control plane, Playwright CDP, and ZIP download archives.
The pinned TS task validates actionTimeoutMs but its default client never applies it.
Its log accumulator permits one response byte after the request exhausts the budget.
Fetching download metadata and content separately can also read different archives.

## Decision

Use a one-attempt async REST adapter and Playwright's async CDP connection. Apply the
requested action timeout and close the local connection in finally. Keep explicit
session release separate from local connection cleanup.

Read an archive once per download task, cap compressed transfer at 100 MiB, inspect
ZIP metadata before decompression, and read at most the requested file limit plus
one byte. Do not extract files onto disk. Keep the combined log request/response text
within its byte budget; an exhausted response budget returns an empty bounded text
with maxBytes zero. These changes deliberately strengthen the pinned TS behavior.

## Consequences

Browser actions require the Playwright package but no local browser download. REST
fixtures run through the actual pinned TS SDK; CDP tests use structural browser fakes.
Live session tests remain separate and need a disposable vendor project. Archives
over the transfer cap require a smaller session or out-of-band retrieval.
