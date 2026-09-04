# ADR-0004: Reject ledger TTLs that round to zero

Status: Accepted. Date: 2026-09-04.

## Context

The pinned TypeScript adapter accepts a positive fractional TTL and rounds down.
A TTL of 0.5 becomes Redis EXPIRE 0, deleting the entire ledger after the append.
Preserving that edge would discard previous records as well as the new record.

## Decision

Require ledger TTLs to be finite and at least one second before provider spend.
Keep rounding down values of one second or more and the existing default.
Record this intentional difference in parity.json and the package environment
contract. This refines ADR-0003's pre-spend configuration validation.

## Consequences

Subsecond configuration fails instead of silently deleting cost records.
The ledger's key, records, and normal expiration behavior remain compatible.
