# ADR-0002: Preserve JSON contracts through async Python REST adapters

Status: Accepted. Date: 2026-09-04.

## Context

A Python translation could rename every JSON field or expose vendor model
objects. Both choices would make comparison and reuse of fixtures harder.
The first GitHub and Slack operations need only small REST surfaces.

## Decision

Use snake_case Python symbols while keeping registered task names and JSON
keys identical to the pinned TS reference. Public DTOs use TypedDict and plain
JSON values. Async raw implementations accept typed injected dependencies.

Use HTTPX for these initial REST adapters, with explicit timeouts and no
transport retries. Vendor policy lives in retry.py; Render retries the durable
operation. Clients are opened and closed within each default implementation
call. Injected clients remain owned by their caller. Credentials are read at
execution time. No HTTP clients are created during import.

Reject a blanket Pydantic dependency or full vendor SDK solely to map these
three operations. Future tasks may justify either internally. Defer tasks-core
until shared mechanism is demonstrated, rather than publish an empty package.

## Consequences

JSON callers keep camelCase fields; Python code uses snake_case. DTOs do not
provide automatic runtime validation. Validate consequential inputs explicitly.
The manifest records deliberate differences. Tests cover transport requests,
responses and failures, not only injected high-level fakes.
