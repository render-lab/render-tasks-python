# Verification evidence

Do not infer live verification from unit tests or an in-process fake context.

| Surface | Hermetic tests | Installed wheels | Local CLI | Real vendor / Render |
| --- | --- | --- | --- | --- |
| GitHub starter tasks | Passed | Passed | Registered; zero-limit read and empty-label write completed | Not run |
| Slack postMessage | Passed | Passed | Registered; console fallback child completed | Not run |
| Two-pack composition | Passed | Passed | Completed with separate child runs | Not run |

## Local verification on 2026-09-04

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
