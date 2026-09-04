# Verification evidence

Do not infer live verification from unit tests or an in-process fake context.

| Surface | Hermetic tests | Installed wheels | Local CLI | Real vendor / Render |
| --- | --- | --- | --- | --- |
| GitHub listNewIssues | Passed | Passed | Completed with real issues | Public GitHub read passed |
| GitHub applyLabels | Passed | Passed | Empty-label no-op completed | Real writes not run |
| Slack postMessage | Passed | Passed | Registered; console fallback child completed | Not run |
| Two-pack composition | Passed | Passed | Completed with separate child runs | Not run |
| LLM classify/summarize | Passed | Passed | Completed as separate children | OpenAI gpt-4o-mini passed |
| Issue triage | Passed | Passed | Dry run completed with one real issue | GitHub + OpenAI passed; hosted Render pending |

## Foundation verification on 2026-09-04

Python 3.12.12, render SDK 1.0.1, Render CLI 2.22.0. All vendor credentials
were unset. No real GitHub/Slack request or production Render run was performed.

- Lint, formatting, strict type checks, and the hermetic suite passed.
- Both sdists built; wheels built from those sdists. Each wheel installed in its
  own clean environment, passed dependency checks, and exported its app.
  Both installed together and composed three package tasks.
- Local CLI registered `github.listNewIssues`, `github.applyLabels`,
  `slack.postMessage`, and `example.issueDigest` on port 8137.
- `example.issueDigest` with `[{"repo":"render-oss/sdk","limit":0}]` completed
  as `trn-dad9uhne8m84ttrpuj1g`, returning
  `{"repo":"render-oss/sdk","issuesProcessed":0,"digestDelivered":false}`.
- Its GitHub child `trn-dad9uhne8m84ttrpuj20` and Slack child
  `trn-dad9uhve8m84ttrpuj2g` both completed and reported the digest run as parent.
- `github.applyLabels` with an empty label list completed as
  `trn-dad9ujne8m84ttrpuj3g`, returning `{"issueNumber":1,"labels":[]}`.
- A controlled `limit:-1` failure (`trn-dad9ujne8m84ttrpuj30`) produced four
  failed attempts, with approximately 1, 2, and 4-second retry waits. The CLI's
  top-level `retries` value remained zero; the attempt records provide the
  evidence. This proves local policy execution, not vendor recovery or replay.

Local run IDs are ephemeral and stop resolving when the dev server exits.
The tested commands are documented in the example README. Production restart
replay, real API behavior, and PyPI installation remain unverified.

No PyPI publication or production deployment has been performed.

GitHub Actions is not enabled yet: the creating OAuth login could push source
code but could not create workflow files. `ci/python-checks.yml` preserves the
check matrix as a template. Move it to `.github/workflows/ci.yml` using an
authorized login to enable CI. Only Python 3.12 has been exercised locally.

## LLM and issue-triage verification on 2026-09-04

Python 3.12.12, Render SDK 1.0.1, CLI 2.22.0, OpenAI SDK 2.54.0.
Lint, formatting, typing, and 103 hermetic tests passed. All three sdists and
wheels built and installed independently and together outside the workspace.

The dev server registered all six tasks on port 8138. The final live input was
`[{"repo":"microsoft/vscode","maxIssues":1,"model":"openai/gpt-4o-mini","dryRun":true}]`.
GitHub and Slack credentials were unset; the OpenAI key was loaded from an
ignored env file. No labels were applied and no Slack message was sent.

- Parent `trn-dadactne8m8251cbupp0` completed with issuesProcessed=1,
  labelsApplied=0, dryRun=true, digestDelivered=false.
- Classify child `trn-dadacu7e8m8251cbupq0` returned bug for issue #334461,
  with 905 input tokens and 38 output tokens.
- Summarize child `trn-dadacvfe8m8251cbupqg` returned a digest with 79 input
  tokens and 85 output tokens. Both LLM children completed in one attempt.
- Initial empty repository reads exercised the no-issue path. The first nonempty
  run exposed SDK singleton-list unwrapping before any LLM request. ADR-0005
  records the fix; six regression cases exercise actual SDK serialization for
  zero, one, and two issues across both examples.

OpenAI is live-verified. Anthropic, Google/Gemini, gateways, Redis ledger writes,
and real Slack/GitHub writes have hermetic coverage only. The recorded cost
values are estimates from pinned price data, not a billing reconciliation.
