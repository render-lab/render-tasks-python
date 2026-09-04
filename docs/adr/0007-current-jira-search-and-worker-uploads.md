# ADR-0007: Current Jira search and Cloudflare Worker uploads

Status: Accepted
Date: 2026-09-04

## Context

The pinned TS adapter calls Jira's retiring `/rest/api/3/search` endpoint and
sends Cloudflare a JSON `body_part` containing JavaScript. The current vendor
APIs require enhanced JQL search and a multipart Worker upload. Reproducing
these requests exactly would preserve known integration defects.

## Decision

Keep task names and result DTOs stable, but correct these two Python transports.
Jira uses `POST /rest/api/3/search/jql` with explicit `summary` and `status`
fields. It requests one page, defaulting to 50 results. A non-negative integral
limit is required; zero returns an empty list without credentials or HTTP.
Fractional, negative, non-finite, boolean, and string limits fail locally.

Cloudflare `deployWorker` accepts a single ES module JavaScript string, matching
the source pack's example. Encode a `metadata` JSON part naming `worker.js` as
`main_module`, and a `worker.js` part with `application/javascript+module`.
Use HTTPX's encoder instead of constructing multipart headers by hand. This
surface does not configure bindings, assets, routes, or compatibility dates;
Cloudflare's default compatibility date applies. No script-format guessing.

Keep the original TS fixture expectations unchanged. Explicit `pythonRequests`
and `pythonExpected` overrides describe these reviewed deviations, while
additional regression tests exercise the current vendor request contracts.
This refines ADR-0006's decision to preserve inherited requests for these two
operations only; the broader parity policy remains in force.

## Consequences

The supported integration takes precedence over wire-level equivalence to an
obsolete reference. Neither documentation checks nor mock HTTP proves a live
vendor operation; keep live verification separate. Search does not promise all
pages or immediate visibility of recent writes. Worker deployment updates a
named script, so live tests must use a dedicated test script.

References: [Jira issue search](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/)
and [Cloudflare upload metadata](https://developers.cloudflare.com/workers/configuration/multipart-upload-metadata/).
