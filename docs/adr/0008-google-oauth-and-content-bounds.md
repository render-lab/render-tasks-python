# ADR-0008: Google OAuth and bounded content helpers

Status: Accepted

## Context

The Google packs share token refresh, and the next batch transfers text and
inline files. These mechanisms belong in registration-free core.

## Decision

Add these helpers in core 0.1.1. Preserve the TS UTF-8 budgets (1 MiB text,
2 MiB binary) and export the separate 1 MiB media-contract constant. Consumers
choose the budget matching their contract; no media-contract package is implied.

Cache Google refresh tokens only within a caller-owned adapter, sharing concurrent
refresh requests. Default dependencies last one task attempt. Cancel a pending
refresh when its last waiter leaves, before its HTTP client closes. Do not echo
OAuth error bodies, which may contain credentials. Direct access tokens take
precedence and are read on each use.

The HTTP decoder rejects nonstandard NaN/Infinity and numeric overflow. Python
accepts these by default, but returning non-finite numbers violates the JSON-only
contract. HTTP tasks preserve their existing malformed-JSON behavior.

## Consequences

Core 0.1.1 must be published before dependent batch packages. It remains unreleased
until the release workflow is explicitly run. Hermetic tests establish behavior;
Google account scopes and live refresh remain tracked in the testing backlog.
