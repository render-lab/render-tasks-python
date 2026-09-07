# ADR-0023: Shared contracts and per-package compatibility baselines

Status: Accepted

## Context

The initial port recorded one TypeScript source revision and used batch fixtures
to check behavior. As either implementation changes, one global revision cannot
express which packs have been reviewed. Matching package versions is insufficient.

## Decision

Keep independent implementations and releases. Use linked PRs for shared behavior
and record each reviewed pack's TypeScript commit in its `parity.json` entry as
`typescriptCommit`. Entries without that field retain the historical `sourceCommit`.
Start with Slack: both repos execute identical `contracts/slack.json` bytes against
real implementations with fake transports. Record its SHA-256 in `sharedContract`.
Compare task names, JSON results, requests, retries, and errors. The HTTP-failure
case checks the operation, status, and response detail; each language retains its
own diagnostic punctuation and HTTP prefix.

The TypeScript repository owns the canonical fixture and drift reporter. A local
sync reads committed Python metadata, verifies fixture bytes at the declared
TypeScript commit, and records the Python commit in a baseline snapshot. CI uses
that snapshot without cross-repository credentials. Missing commits fail; source
changes produce a review report, not an automatic claim of incompatibility.

## Consequences

Both normal CI suites exercise the shared Slack cases. Other packs keep their
historical fixtures until migrated. Snapshots require an explicit update after
reviewed Python changes; they do not discover newer Python commits automatically.
Neither fixture success nor a clean drift report establishes live vendor behavior.
Automatic porting, issue creation, and coordinated releases remain separate work.
