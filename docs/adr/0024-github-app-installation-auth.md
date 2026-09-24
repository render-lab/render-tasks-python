# ADR-0024: GitHub App installation auth

Status: Accepted

## Context

`render-lab-tasks-github` sent `GITHUB_TOKEN` as its only credential. An
installation token expires after one hour, and each task run reads the service
environment, so teams used personal access tokens. TypeScript ADR-0031 in
`render-lab/render-tasks` gives the reasons for GitHub App auth and the shared
environment contract. This ADR records only the Python choices.

## Decision

The client uses GitHub App auth when one or more `GITHUB_APP_*` variables are
set, then `GITHUB_TOKEN`, then no auth. The variable names, the order, and the
missing-variable error are the same as in TypeScript.

Sign the app JWT with PyJWT and its `crypto` extra. The client exchanges the JWT
through the `httpx` client that the caller injects. `githubkit` and PyGithub can
authenticate as apps, but each adds a second HTTP client to a package that uses
`httpx` for all requests.

`InstallationAuth` mints the installation token and keeps it until 60 seconds
before it expires. In TypeScript, `@octokit/auth-app` does this caching. A lock
makes sure that concurrent operations on one client mint one token.

If a request gets a 401 in the 5 seconds after the client mints a token, the
client tries again after 1, 2, and 3 seconds. `@octokit/auth-app` uses the same
policy because GitHub can reject a new token until it replicates. This retry is
an exception to the rule that task clients have no retry loops. `GITHUB_RETRY`
in `retry.py` does not change.

## Consequences

Workflows can act as an app that an organization owns. Each client instance
mints its own token, so each task run that uses app auth mints at least one
token. Tests inject a
clock and a sleep function, so they do not wait. Hermetic tests do not prove
that the flow works with a real app; `liveVerified` stays false until a live run
passes.
