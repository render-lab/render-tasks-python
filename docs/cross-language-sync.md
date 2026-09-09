# Keep Python and TypeScript task packs compatible

Follow the [cross-language process in the TypeScript repository](https://github.com/render-lab/render-tasks/blob/main/docs/cross-language-sync.md).
A feature or bug can start in either language. Link the implementation PRs, review
shared JSON behavior, and document intentional language differences.

## Slack pilot

Copy the canonical TypeScript `contracts/slack.json` without changing its bytes.
Run the fixture in both repos. In Python:

```sh
uv run pytest tests/test_slack_shared_contract.py
```

The ordinary CI suite includes these tests with network access disabled. The
fixture covers all ten Slack tasks, including pending polls, routing, retries,
and API failures. It checks the implementation through fake HTTP transports;
passing does not establish live Slack compatibility.

After reviewing the results, update the Slack entry in `parity.json`:

- `typescriptCommit`: the exact TypeScript commit containing the checked behavior.
- `sharedContract.path`: `contracts/slack.json`.
- `sharedContract.sha256`: the SHA-256 of those exact bytes.

Commit the fixture, implementation, and metadata together. Keep the global
`sourceCommit` for historical fixtures; checking one pack does not advance the
others. Run all checks listed in `AGENTS.md` before opening the PR.

After the Python change merges, refresh the snapshot from the TypeScript checkout:

```sh
python3 scripts/cross_language.py sync-baseline --python-repo ../render-tasks-python
python3 scripts/cross_language.py report
```

The supplied Python checkout must be at the intended committed revision. The sync
ignores uncommitted files and rejects mismatched fixture bytes or hashes. Commit
the generated snapshot in a linked follow-up PR. Until refreshed, the report knows
only the previously recorded Python revision.
