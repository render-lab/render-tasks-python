# Issue digest

Compose the GitHub and Slack packs into a durable two-step workflow. This starter
example lists issues and summarizes them as a message without an LLM. It never
applies labels. The later issue-triage port will add classification and labeling.

From the repository root:

```sh
uv sync --all-packages
render workflows dev -- uv run python -m examples.issue_digest.main
```

In another terminal:

```sh
render workflows tasks list --local
render workflows tasks runs start example.issueDigest --local \
  --input='[{"repo":"render-oss/sdk","limit":5}]'
```

By default GitHub reads public issues and Slack prints to the console. Copy
`.env.example` from this directory to the repository root as `.env` to configure
credentials. A webhook enables actual delivery; a bot token plus an input
`channel` selects Slack's Web API instead. Both routes send real messages.

For a local registration/chaining smoke run with no vendor calls, ensure all
three credential variables are unset and there is no root `.env`, then use
`limit: 0`. The GitHub child returns immediately and Slack uses console fallback.
This tests real SDK dispatch via the local CLI, not production or vendor delivery.

The raw package implementations can be re-registered with injected dependencies;
see the composition tests. Fake contexts do not reproduce durable checkpointing.
