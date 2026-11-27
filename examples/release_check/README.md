# Release check

Composes Braintrust and LangSmith evaluation gates, then reads a LaunchDarkly
flag's environment state. A failed gate stops the workflow. This example does
not enable a flag, apply an approval, or start an evaluation.

Configure the credentials from `.env.example` in an ignored local env file.
Each service needs an existing test experiment/flag and read access.

```sh
uv sync --all-packages --locked
render workflows dev --env-file .env.local -- uv run python -m examples.release_check.main
```

```sh
render workflows tasks runs start release.check --local \
  --input='[{"braintrustExperimentId":"BT_ID","langsmithExperimentId":"LS_ID","scoreKey":"quality","minimumScore":0.8,"projectKey":"default","flagKey":"test-flag","environmentKey":"test"}]'
```

`evaluationsPassed` reports that both configured minimum-score gates returned
success. `enabled` and `version` describe the flag at read time, not a lock or
permission to deploy. There is no cross-vendor transaction; evaluation data and
flag state can change after these reads.

Hermetic dispatch tests only. Local CLI, vendor permissions, and hosted execution
remain in [the live backlog](https://github.com/render-lab/render-tasks-python/issues/1).
New hosted test deployments belong to `taskpack-test` / `testing`.
