# ADR-0005: Normalize singleton issue results in workflow consumers

Status: Accepted. Date: 2026-09-04.

## Context

Live local triage failed with one issue despite passing fake-context tests.
Render SDK 1.0.1 post_callback leaves list results unwrapped, while run_subtask
unwraps any one-element list. A list containing one issue therefore reaches
ctx.run's caller as a dictionary. Empty and multi-item lists remain lists.
Version 1.0.1 is the latest published release at verification time.

## Decision

In both example consumers, normalize a dictionary returned by github.listNewIssues
to a one-item list immediately after ctx.run. Keep the task and raw implementation
returning their existing list DTO, and retain the exact SDK pin. Do not patch the
SDK or introduce a replacement registry. Document the limitation for pack users.

A hermetic regression test uses the actual SDK post_callback, run_subtask, and
WorkflowTaskContext with only transport responses stubbed. Test both examples
with zero, one, and two issues. Repeat the real nonempty local workflow run.

## Consequences

Consumers work with the current SDK and remain compatible if a future SDK fixes
its result framing. Raw implementation callers receive lists as usual. Remove
the normalization once an SDK upgrade passes the same transport regression.
The upstream SDK issue remains unresolved; pack coverage cannot imply otherwise.
