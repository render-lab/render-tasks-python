# ADR-0021: Explicit core response retries

Status: Accepted

## Context

The pinned TS core exports an optional bounded response-retry mechanism and a
cadence builder. Omitting them left the support library incomplete. Default
Python task transports deliberately leave all retries to the durable runtime.

## Decision

Port `HttpRetryOptions` as an explicit caller option. It retries only 429/5xx
responses, at most `max_retries` times, honors Retry-After, and otherwise uses
capped exponential full jitter. Retry-After above the maximum delay propagates
the response immediately instead of sleeping. It does not retry transport errors. Sleep and
randomness are injectable. Cancellation propagates. Every task pack continues
to use the default single-attempt client.

Port `await_retry` as a dictionary of Python SDK Retry keyword arguments. The
consumer constructs `Retry(**await_retry(...))`; core does not import or depend
on Render. Invalid cadence/delay configurations fail before any request.

## Consequences

This is a narrow, explicit exception to the no in-process HTTP retry rule for
callers who opt in. It does not enable hidden retries in existing tasks. Core
remains registration-free and independently installable without Render.
