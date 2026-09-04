# ADR-0012: Native PostgreSQL placeholders and JSON results

Status: Accepted

## Context

The TS pack accepts SQL with PostgreSQL `$1` placeholders and uses pg for both
single statements and transactions. Python drivers differ in placeholder syntax,
transaction defaults, and returned date/decimal/binary values.

## Decision

Use psycopg 3's AsyncRawCursor to preserve native placeholders, with autocommit
for individual queries and explicit transaction contexts for batches. Connections
close after each default invocation; no driver retries are added. Injected database
ports can own a longer-lived connection. See the
[driver cursor documentation](https://www.psycopg.org/psycopg3/docs/advanced/cursors.html).

Convert decimal/UUID values to strings, dates/times to ISO strings, and binary to
Node Buffer-shaped JSON. Reject unsupported objects and non-finite floats. Preserve
JSON objects and SQL arrays. Generated upserts validate and quote every identifier,
as vector operations already do; callers needing schema-qualified or unusual
identifiers use explicit SQL instead. Source upsert accepted arbitrary trusted
identifier text, so this is a documented narrowing.

## Consequences

Raw query/execute still accept caller-authored SQL. Transactions and migration
ledger writes are atomic, but ambiguous commit failures can replay writes under
the inherited durable retry policy. Concurrent migrations may race before their
transaction and require retry. TLS verification modes map explicitly to libpq;
live private-network, certificate, pgvector and failure recovery checks remain
pending. No simulated driver test is counted as live evidence.
