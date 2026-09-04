# ADR-0006: Shared HTTP mechanism and batch contract fixtures

Status: Accepted

## Context

Ten additional vendor packs need the same lazy authentication, JSON transport,
error handling, and injectable HTTP seam. Copying this mechanism into each pack
would make fixes drift. HubSpot and Linear use TypeScript SDKs; Python can retain
the task JSON behavior using direct HTTP without requiring equivalent SDKs.

## Decision

Extract a registration-free `render-lab-tasks-core` subset for HTTP and polling.
The package depends only on HTTPX. It makes one attempt per call and lets vendor
Retry policies own durable retries. Do not port the TS core's optional internal
backoff exception until a consumer establishes a need and the Python rule changes.
The remaining core exports are explicitly unported.

Each new pack exposes a typed vendor Protocol whose methods accept the task DTOs,
a caller-owned HTTP client adapter, and context-managed default dependencies.
This Python injection seam need not copy the TS SDK's positional method arguments.
Task files retain typed raw implementations and separately registered wrappers.

Record shared JSON fixtures by executing the pinned TS raw implementations with
fake HTTP or vendor SDK boundaries. Reuse those outputs in hermetic Python tests;
for REST ports also compare requests. SDK-backed ports compare recorded SDK
arguments with the Python request variables/body. This is behavioral evidence,
not live vendor verification. Check SDK definitions and official API docs when
translating SDK calls into HTTP.

Reject CR, LF, and quote characters in Jira attachment filenames before making a
request. The TS implementation interpolates filenames directly into a multipart
header. This narrow validation intentionally closes that malformed-header case.

## Consequences

New vendor wheels require the core wheel; build and test dependencies together,
then publish core before its dependents. Core has no `.tasks` module, so artifact
checks distinguish supporting packages from task packs. No placeholder publication.
Fixtures preserve inherited limitations such as GitLab treating manual pipelines
as green, Discord requiring an interaction store for button waits, Jira's legacy
search endpoint, and the TS Cloudflare Worker upload request shape. Full registered
task coverage does not imply every vendor endpoint is live verified.
