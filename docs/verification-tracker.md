# Verification evidence

Open work: [live-testing backlog](https://github.com/render-lab/render-tasks-python/issues/1) contains per-task checklists, missing
accounts/credentials, test resources, and completion criteria. See also the
[sister-repo backlog](https://github.com/render-lab/render-tasks/issues/26). Jira and Cloudflare live checks are deferred
until test accounts are available; no account setup is required now.

Do not infer live verification from unit tests or an in-process fake context.

| Surface | Hermetic tests | Installed wheels | Local CLI | Real vendor / Render |
| --- | --- | --- | --- | --- |
| GitHub listNewIssues, getIssue | Passed | Passed | Completed with real issues | Public GitHub read passed locally and on Render |
| GitHub applyLabels | Passed | Passed | Label applied and read back | Passed on Render via relay. Label confirmed and removed |
| Slack openThread, postMessage, addReaction, awaitReaction | Passed | Passed | Real messages and reaction via connector | Passed on Render via connector |
| Two-pack composition | Passed | Passed | Completed with separate child runs | Not run |
| LLM complete | Passed | Passed | — | OpenAI gpt-4o-mini passed on Render |
| LLM classify/summarize/extractStrict | Passed | Passed | Classify and summarize ran as children | OpenAI gpt-4o-mini passed on Render |
| Issue triage | Passed | Passed | Dry run completed with one real issue | GitHub + OpenAI hosted dry run passed |
| HTTP, Postgres and Key Value (13 operations) | Passed | Passed | See run log | Passed on Render |
| Render control plane (6 operations) | Passed | Passed | Real services | Passed on Render via authenticated relay |
| Exa search, getContents, answer | Passed | Passed | Direct API | Passed on Render directly |
| Notion and Gmail (8 operations) | Passed | Passed | Seven operations via connector | Passed on Render via connectors. Direct authentication pending |
| Wave 5 production usage and vector readback (33 operations) | Passed | Passed | — | Passed on Render. See the [run log](#production-usage-checks-on-december-14-2026). |
| Wave 6 (15 operations) | Passed | Passed | — | Passed on Render. See the [run log](#wave-6-on-december-14-2026). |
| Wave 7 (20 operations) | Passed | Passed | — | Passed on Render. See the [run log](#wave-7-on-december-14-2026). |
| Wave 8 (17 operations) | Passed | Passed | — | Passed on Render. See the [run log](#wave-8-on-december-14-2026). |
| Wave 9 (9 operations) | Passed | Passed | — | Passed on Render. See the [run log](#wave-9-on-december-14-2026). |

## Recording verification

Record successful checks in **[parity.json](../parity.json) → `verification`** under `checks`. Use the exact registered
task names, the UTC date the evidence was recorded (`YYYY-MM-DD`), and a short
public description of the scenario and observed result. Keep run references and
test conditions in this tracker. Never include request bodies or credentials.

- `live` means the operation succeeded against the real service.
- `hosted-live` also confirms execution on a deployed Render workflow.
- `hosted-fixture` documents orchestration with simulated responses. It adds
  no live coverage. Record only task calls, excluding inline flow steps.

Group tasks only when the same evidence covers all of them. A console fallback,
empty write, failed run, or package installation cannot establish live coverage.
Counts include each task once per language. Dates describe historical evidence,
without certifying later releases. Remove obsolete names when a task retires
and keep the historical narrative here.


Set each task’s `liveVerification` to its strongest result (`hosted-live`,
`live`, or `not-run` for no real service evidence). Run
`uv run pytest tests/test_verification.py tests/test_registration.py`.
After commit, refresh the TypeScript website with `sync:python` at that SHA.

## Wave 9 on December 14, 2026

We ran 9 operations on Render Workflows from `3cb8169`.
Each runner called Exa directly. We compared the completed agent output and
the Webset item with separate API reads. The cancellation checks targeted
separate runs. We verified each monitor’s schedule and deleted it before it
could run. We removed all scratch resources, key copies and temporary workflows.

| Operation | Pack version | Connection | Successful task runs |
| --- | --- | --- | --- |
| `exa.startAgent` | 0.1.2 | Direct API | `trn-08t4gdcg0k4kr2ptg00dn9sbg`, `trn-08t4gdcg0kd7gf9hg00as8opg` |
| `exa.awaitAgent` | 0.1.2 | Direct API | `trn-08t4gdcg0k5cr2ptg00dn9sc0` |
| `exa.cancelAgent` | 0.1.2 | Direct API | `trn-08t4gdcg0kdkr2ptg00dn9sd0` |
| `exa.createWebset` | 0.1.2 | Direct API | `trn-08t4gdcg0k4ngf9hg00as8op0`, `trn-08t4gdcg0kd6ensj000af8av0` |
| `exa.awaitWebset` | 0.1.2 | Direct API | `trn-08t4gdcg0k6mensj000af8atg` |
| `exa.listWebsetItems` | 0.1.2 | Direct API | `trn-08t4gdcg0kfkr2ptg00dn9sdg` |
| `exa.createWebsetMonitor` | 0.1.2 | Direct API | `trn-08t4gdcg0kjk8raq000dpv2d0` |
| `exa.cancelWebset` | 0.1.2 | Direct API | `trn-08t4gdcg0keeensj000af8b00` |
| `exa.deleteWebset` | 0.1.2 | Direct API | `trn-08t4gdcg0kfc8raq000dpv2cg`, `trn-08t4gdcg0kndfd7bs73aac190` |

## Slack release verification on December 14, 2026

Both PyPI artifacts for `render-lab-tasks-slack==0.1.4` matched the
[release manifest](https://github.com/render-lab/render-tasks-python/actions/runs/49318112624)
by SHA-256. A fresh installation passed all 19 shared Slack contract tests.
The hosted checks below used the Wave 8 source revision.

## Wave 8 on December 14, 2026

We ran 17 operations on Render Workflows from `71b474a`.
We used the connected accounts through an authenticated relay. The runners
received only the test data and no account credentials. Gmail recipients were
restricted to the same mailbox. We checked scheduled Slack delivery and the
two uploaded files, then removed the test content and stopped the runners.

Slack results refer to the source revision above, which replaces the retired
upload endpoint. The connector supplied the permalink from the parent post.
These checks exclude direct bot authentication, Gmail OAuth setup and
a direct call to Slack's permalink endpoint. We excluded two TypeScript
channel-history runs because the relay paired text with the wrong timestamp.
The listed rerun matched the edited message and its timestamp.

| Operation | Pack version | Connection | Successful task runs |
| --- | --- | --- | --- |
| `slack.updateMessage` | 0.1.3 | Connector | `trn-08t4gdcfvsb5fd7bs73aac0kg` |
| `slack.listChannelHistory` | 0.1.3 | Connector | `trn-08t4gdcfvshc8raq000dpv20g` |
| `slack.awaitReply` | 0.1.3 | Connector | `trn-08t4gdcfvsg5fd7bs73aac0lg` |
| `slack.getPermalink` | 0.1.3 | Connector | `trn-08t4gdcfvselfd7bs73aac0l0` |
| `slack.scheduleMessage` | 0.1.3 | Connector | `trn-08t4gdcfvs4lfd7bs73aac0k0` |
| `slack.uploadFile` | 0.1.3 | Connector | `trn-08t4gdcfvsita58i000bsgmm0` |
| `gmail.send` | 0.1.2 | Connector | `trn-08t4gdcfvt16ensj000af8aj0` |
| `gmail.getMessage` | 0.1.2 | Connector | `trn-08t4gdcfvt4s8raq000dpv210` |
| `gmail.draft` | 0.1.2 | Connector | `trn-08t4gdcfvsvla58i000bsgmng` |
| `gmail.reply` | 0.1.2 | Connector | `trn-08t4gdcfvtcvgf9hg00as8ocg` |
| `gmail.getThread` | 0.1.2 | Connector | `trn-08t4gdcfvthdfd7bs73aac0mg` |
| `gmail.awaitReply` | 0.1.2 | Connector | `trn-08t4gdcfvtimensj000af8ak0` |
| `gmail.forward` | 0.1.2 | Connector | `trn-08t4gdcfvtpvgf9hg00as8oeg` |
| `gmail.createLabel` | 0.1.2 | Connector | `trn-08t4gdcfvsqta58i000bsgmn0` |
| `gmail.label` | 0.1.2 | Connector | `trn-08t4gdcfvt7la58i000bsgmp0` |
| `gmail.archive` | 0.1.2 | Connector | `trn-08t4gdcfvtts8raq000dpv220` |
| `gmail.trash` | 0.1.2 | Connector | `trn-08t4gdcfvu1sr2ptg00dn9s2g` |

## Wave 7 on December 14, 2026

We ran 20 operations on Render Workflows from `08fe955`.
A temporary authenticated relay limited writes to disposable resources.
Credentials stayed outside the deployed workflows. The read checks also
covered two public repositories, the merged Wave 6 pull request and a live
playground deployment. Only the test resources received writes.

We dispatched a check on an isolated branch and confirmed its success on
the exact head before merging it. The relay pinned the merge to that commit.
Each runner used a private service and a Postgres database in the playground. We removed the test resources afterward.
These checks do not cover direct authentication or a failed merge check.

| Operation | Pack version | Connection | Successful task runs |
| --- | --- | --- | --- |
| `github.listOrganizationRepositories` | 0.1.3 | Relay | `trn-08t4gdcfva2da58i000bsgm9g` |
| `github.getBranch` | 0.1.3 | Relay | `trn-08t4gdcfva3ngf9hg00as8nug`, `trn-08t4gdcfvcc7gf9hg00as8o40` |
| `github.getPR` | 0.1.3 | Relay | `trn-08t4gdcfva56ensj000af8a7g`, `trn-08t4gdcfvce4r2ptg00dn9rng` |
| `github.ensureOrganizationRepository` | 0.1.3 | Relay | `trn-08t4gdcfvbrs8raq000dpv1kg`, `trn-08t4gdcfvc0kr2ptg00dn9rm0` |
| `github.updateRepository` | 0.1.3 | Relay | `trn-08t4gdcfvc4uensj000af8a80` |
| `github.createIssue` | 0.1.3 | Relay | `trn-08t4gdcfvc6kr2ptg00dn9rmg` |
| `github.commentOnIssue` | 0.1.3 | Relay | `trn-08t4gdcfvc86ensj000af8a90` |
| `github.dispatchWorkflow` | 0.1.3 | Relay | `trn-08t4gdcfvcffgf9hg00as8o50` |
| `github.mergeWhenGreen` | 0.1.3 | Relay | `trn-08t4gdcfvcl4r2ptg00dn9ro0` |
| `github.deleteBranch` | 0.1.3 | Relay | `trn-08t4gdcfvcteensj000af8aa0` |
| `github.deleteRepository` | 0.1.3 | Relay | `trn-08t4gdcfvd4eensj000af8acg` |
| `render.createPrivateService` | 0.1.3 | Relay | `trn-08t4gdcfvbic8raq000dpv1k0` |
| `render.ensureService` | 0.1.3 | Relay | `trn-08t4gdcfvca48raq000dpv1m0` |
| `render.awaitInitialDeployId` | 0.1.3 | Relay | `trn-08t4gdcfvb6s8raq000dpv1j0`, `trn-08t4gdcfvc9c8raq000dpv1lg` |
| `render.triggerDeploy` | 0.1.3 | Relay | `trn-08t4gdcfvcblfd7bs73aac0ag` |
| `render.awaitDeploy` | 0.1.3 | Relay | `trn-08t4gdcfvb7s8raq000dpv1jg`, `trn-08t4gdcfvccta58i000bsgmc0` |
| `render.scaleService` | 0.1.3 | Relay | `trn-08t4gdcfvcis8raq000dpv1o0`, `trn-08t4gdcfvckda58i000bsgmcg` |
| `render.suspendService` | 0.1.3 | Relay | `trn-08t4gdcfvcn4r2ptg00dn9rog` |
| `render.resumeService` | 0.1.3 | Relay | `trn-08t4gdcfvcolfd7bs73aac0cg` |
| `render.provisionPostgres` | 0.1.3 | Relay | `trn-08t4gdcfvbicr2ptg00dn9rlg`, `trn-08t4gdcfvc4vgf9hg00as8o20` |

## Wave 6 on December 14, 2026

We ran 15 operations on Render Workflows from `e710661`.
A temporary sandbox served a GraphQL schema, a signed test payload and a
skill file. The webhook task checked the payload locally within its hosted run.
The model calls used OpenAI `gpt-4o-mini` with synthetic inputs.

The Notion connector created a private database and searched within a scratch
page. It confirmed the matching child page went to Trash. These checks do
not establish direct integration permissions or workspace-wide search.
An authenticated relay forwarded provisioning calls to Render. The Key Value
tasks used the new instance directly over the private network. We removed
the scratch data, credentials, instances, workflows and sandbox afterward.

| Operation | Pack version | Connection | Successful task runs |
| --- | --- | --- | --- |
| `http.graphql` | 0.1.3 | Direct | `trn-08t4gdcfug14r2ptg00dn9r80`, `trn-08t4gdcfug2lfd7bs73aabvlg`, `trn-08t4gdcfug3mensj000af89t0` |
| `http.webhookVerify` | 0.1.3 | Signed payload | `trn-08t4gdcfug4vgf9hg00as8ni0`, `trn-08t4gdcfug5lfd7bs73aabvmg` |
| `llm.loadSkill` | 0.1.3 | Direct | `trn-08t4gdcfug148raq000dpv0kg` |
| `llm.chat` | 0.1.3 | Direct | `trn-08t4gdcfug2lfd7bs73aabvl0` |
| `llm.moderate` | 0.1.3 | Direct | `trn-08t4gdcfug44r2ptg00dn9r8g`, `trn-08t4gdcfug5dfd7bs73aabvm0` |
| `llm.rerank` | 0.1.3 | Direct | `trn-08t4gdcfug6s8raq000dpv0l0` |
| `llm.translate` | 0.1.3 | Direct | `trn-08t4gdcfug8fgf9hg00as8nig` |
| `notion.createDatabase` | 0.1.2 | Connector | `trn-08t4gdcfuguc8raq000dpv150` |
| `notion.search` | 0.1.2 | Connector | `trn-08t4gdcfuh67gf9hg00as8njg` |
| `notion.archivePage` | 0.1.2 | Connector | `trn-08t4gdcfuh7mensj000af89ug` |
| `render.provisionKeyValue` | 0.1.3 | Relay | `trn-08t4gdcfugis8raq000dpv0mg`, `trn-08t4gdcfugotfd7bs73aabvo0` |
| `kv.incr` | 0.1.2 | Direct | `trn-08t4gdcfuhnsr2ptg00dn9rb0`, `trn-08t4gdcfuhnuensj000af89v0`, `trn-08t4gdcfuhokr2ptg00dn9rbg` |
| `kv.listPush` | 0.1.2 | Direct | `trn-08t4gdcfuhpdfd7bs73aabvtg` |
| `kv.listRange` | 0.1.2 | Direct | `trn-08t4gdcfuhq6ensj000af89vg`, `trn-08t4gdcfuhqtfd7bs73aabvu0`, `trn-08t4gdcfuhtdfd7bs73aabvv0` |
| `kv.delete` | 0.1.2 | Direct | `trn-08t4gdcfuhrlfd7bs73aabvug`, `trn-08t4gdcfuhsmensj000af8a00` |

## Production usage checks on December 14, 2026

Wave 5 ran 33 operations on Render Workflows. We selected 32 from completed
production runs and added `postgres.searchVectors` to check the stored rows
before and after deletion. The table lists the dedicated verification runs.

We ran the first 31 operations from `3482dac`. We then ran `notion.appendBlock`
and `notion.pageToMarkdown` from `1939d1f`. The Markdown readback returned
one block matching the paragraph we appended to a private scratch page.
The relay mapped the connector’s text to a paragraph. Block IDs remain unverified.

OpenAI, Key Value and Postgres used direct connections. A temporary Render
sandbox relayed GitHub and Sanity requests with credentials held locally.
The Sanity checks used unpublished drafts and the raw query perspective.
The Notion and Gmail checks used authenticated connectors. They do not
establish direct OAuth, integration permissions or complete directory and
mailbox enumeration. We closed the temporary issues and draft pull requests,
removed the test branches and cleaned up the scratch data.

| Operation | Pack version | Transport | Successful task runs |
| --- | --- | --- | --- |
| `llm.openCostLedger` | 0.1.3 | Direct API | `trn-08t4gdcft20lfd7bs73aabv70` |
| `llm.extract` | 0.1.3 | Direct API | `trn-08t4gdcft21cr2ptg00dn9qk0` |
| `llm.embed` | 0.1.3 | Direct API | `trn-08t4gdcft22tfd7bs73aabv7g` |
| `llm.costReport` | 0.1.3 | Direct API | `trn-08t4gdcft24dfd7bs73aabv80`, `trn-08t4gdcft256ensj000af89b0` |
| `postgres.setupVectorStore` | 0.1.2 | Direct SQL | `trn-08t4gdcft13vgf9hg00as8n0g`, `trn-08t4gdcft14vgf9hg00as8n10` |
| `postgres.upsertVectors` | 0.1.2 | Direct SQL | `trn-08t4gdcft15k8raq000dpuvsg` |
| `postgres.execute` | 0.1.2 | Direct SQL | `trn-08t4gdcft16eensj000af8990`, `trn-08t4gdcft1bla58i000bsgl1g` |
| `postgres.searchVectors` | 0.1.2 | Direct SQL | `trn-08t4gdcft177gf9hg00as8n1g`, `trn-08t4gdcft17vgf9hg00as8n20`, `trn-08t4gdcft1asr2ptg00dn9qi0` |
| `postgres.deleteVectors` | 0.1.2 | Direct SQL | `trn-08t4gdcft195a58i000bsgl10`, `trn-08t4gdcft1a4r2ptg00dn9qhg` |
| `github.getRepository` | 0.1.3 | Relay | `trn-08t4gdcft43kr2ptg00dn9qlg` |
| `github.searchRepositories` | 0.1.3 | Relay | `trn-08t4gdcft44uensj000af89eg` |
| `github.searchCode` | 0.1.3 | Relay | `trn-08t4gdcft46dfd7bs73aabva0` |
| `github.createBranch` | 0.1.3 | Relay | `trn-08t4gdcft47lfd7bs73aabvag` |
| `github.commitFile` | 0.1.3 | Relay | `trn-08t4gdcft4sk8raq000dpv01g` |
| `github.commitFiles` | 0.1.3 | Relay | `trn-08t4gdcft4u4r2ptg00dn9qp0` |
| `github.getFileContents` | 0.1.3 | Relay | `trn-08t4gdcft51sr2ptg00dn9qpg` |
| `github.listTree` | 0.1.3 | Relay | `trn-08t4gdcft52s8raq000dpv020` |
| `github.openPR` | 0.1.3 | Relay | `trn-08t4gdcft54cr2ptg00dn9qq0` |
| `github.listPRs` | 0.1.3 | Relay | `trn-08t4gdcft55lfd7bs73aabvcg` |
| `github.reviewPR` | 0.1.3 | Relay | `trn-08t4gdcft577gf9hg00as8n6g` |
| `github.updateIssue` | 0.1.3 | Relay | `trn-08t4gdcft33mensj000af89c0` |
| `notion.listUsers` | 0.1.2 | Connector | `trn-08t4gdcft4hcr2ptg00dn9qmg` |
| `notion.queryDatabase` | 0.1.2 | Connector | `trn-08t4gdcft4jeensj000af89fg` |
| `notion.updateProperties` | 0.1.2 | Connector | `trn-08t4gdcft4o4r2ptg00dn9qog` |
| `notion.queryDataSource` | 0.1.2 | Connector | `trn-08t4gdcft4qngf9hg00as8n5g` |
| `notion.createComment` | 0.1.2 | Connector | `trn-08t4gdcft54dfd7bs73aabvc0` |
| `notion.listComments` | 0.1.2 | Connector | `trn-08t4gdcft57ngf9hg00as8n70` |
| `notion.appendBlock` | 0.1.2 | Connector | `trn-08t4gdcftjkcr2ptg00dn9qug` |
| `notion.pageToMarkdown` | 0.1.2 | Connector | `trn-08t4gdcftjn6ensj000af89m0` |
| `gmail.listLabels` | 0.1.2 | Connector | `trn-08t4gdcft4hcr2ptg00dn9qn0` |
| `sanity.createDocument` | 0.1.2 | Relay | `trn-08t4gdcft2qvgf9hg00as8n30` |
| `sanity.getDocument` | 0.1.2 | Relay | `trn-08t4gdcft2ss8raq000dpuvvg` |
| `sanity.query` | 0.1.2 | Relay | `trn-08t4gdcft2u5a58i000bsgl60` |

## Hosted checks on December 14, 2026

23 operations passed on Render Workflows from `66e2829`. This brings
the first ten packs to 41 of 132 operations with hosted evidence per language.
The other 91 have no live record. The table covers the reruns and new checks.

The tasks called OpenAI and Exa directly. A temporary authenticated relay
forwarded the GitHub and Render calls with credentials held locally. Slack,
Gmail and Notion used authenticated connectors through the relay. The
Notion connector exposed paragraph text and count. Gmail used a single
self-addressed draft. No email was sent. We removed test data afterward.

| Operation | Transport | Successful task runs |
| --- | --- | --- |
| `llm.complete` | Direct API | `trn-08t4gdcfslf7gf9hg00as8mr0` |
| `github.applyLabels` | Authenticated relay | `trn-08t4gdcfslf5fd7bs73aaburg` |
| `render.createProject` | Authenticated relay | `trn-08t4gdcfslf4r2ptg00dn9qag`, `trn-08t4gdcfslhk8raq000dpuvf0` |
| `render.provisionService` | Authenticated relay | `trn-08t4gdcfslidfd7bs73aabus0` |
| `render.getService` | Authenticated relay | `trn-08t4gdcfsltc8raq000dpuvfg` |
| `render.getDeployDiagnostics` | Authenticated relay | `trn-08t4gdcfslu5a58i000bsgkmg` |
| `render.deleteResource` | Authenticated relay | `trn-08t4gdcfsm1s8raq000dpuvh0`, `trn-08t4gdcfsm3da58i000bsgkn0` |
| `render.deleteProject` | Authenticated relay | `trn-08t4gdcfsm45a58i000bsgko0`, `trn-08t4gdcfsm5kr2ptg00dn9qcg` |
| `notion.upsertByProperty` | Connector | `trn-08t4gdcfsm1c8raq000dpuvg0`, `trn-08t4gdcfsmmdfd7bs73aabutg` |
| `notion.upsertPage` | Connector | `trn-08t4gdcfsmqta58i000bsgkpg` |
| `notion.getPage` | Connector | `trn-08t4gdcfsne48raq000dpuvm0` |
| `notion.listBlocks` | Connector | `trn-08t4gdcfsnhmensj000af894g` |
| `gmail.search` | Connector | `trn-08t4gdcfso1cr2ptg00dn9qdg` |
| `gmail.getFullThread` | Connector | `trn-08t4gdcfso3lfd7bs73aabv10` |
| `gmail.labelThread` | Connector | `trn-08t4gdcfso8sr2ptg00dn9qe0`, `trn-08t4gdcfsoc5fd7bs73aabv1g` |
| `gmail.draftReply` | Connector | `trn-08t4gdcfsoeta58i000bsgks0` |
| `slack.openThread` | Connector | `trn-08t4gdcfsmok8raq000dpuvjg` |
| `slack.postMessage` | Connector | `trn-08t4gdcfsncta58i000bsgkr0` |
| `slack.addReaction` | Connector | `trn-08t4gdcfsmuc8raq000dpuvl0` |
| `slack.awaitReaction` | Connector | `trn-08t4gdcfsn24r2ptg00dn9qd0` |
| `exa.search` | Direct API | `trn-08t4gdcfsduk8raq000dpuvag` |
| `exa.getContents` | Direct API | `trn-08t4gdcfsdvc8raq000dpuvb0` |
| `exa.answer` | Direct API | `trn-08t4gdcfse048raq000dpuvbg` |

## Research and inbox checks on December 14, 2026

Ten operations passed from source at `dd882e3`. Exa ran on the local Render CLI.
Gmail and Notion ran on the local Render CLI. We forwarded the packs' HTTP
requests through authenticated connectors and checked the results in each
service. These tests cover the selected operations with connector translation.
Direct OAuth, Notion integration permissions and hosted connector delivery
remain untested.

- Exa 0.1.2 ran on the local Render CLI. A bounded search found the Render Workflows docs, content retrieval returned 1,400 characters and the answer included eight citations, including Render.
- Notion 0.1.2 used a local connector transport on a private database. Two upserts matched one page. Reading it confirmed the update and one copy of the paragraph. Block IDs and token authentication were outside this check.
- Gmail 0.1.2 used a local connector transport to find a self-addressed draft and read its thread. The body contained the expected test text.
- Gmail 0.1.2 used a local connector transport to add and remove a star on a single-message thread and save an unsent reply in that thread. No email was sent.

The Notion transport used a title match and a single paragraph. The connector
returns Markdown, so the block check covers text and count only. We moved
the scratch database and parent page to Trash. Gmail used a draft as the seed.
We verified the star change by reading the label state after each write. We
confirmed that the reply was a draft on the same thread, moved the drafts to
Trash and found no matching sent mail.

| Task | Runner | Successful run IDs |
| --- | --- | --- |
| `exa.answer` | Local CLI | `trn-dcfs1eve8m88rndngnug` |
| `exa.getContents` | Local CLI | `trn-dcfs1ene8m88rndngnu0` |
| `exa.search` | Local CLI | `trn-dcfs1e7e8m88rndngntg` |
| `gmail.draftReply` | Local CLI | `trn-dcfs5ave8m8bas4okn0g` |
| `gmail.getFullThread` | Local CLI | `trn-dcfs56fe8m8bas4okmv0` |
| `gmail.labelThread` | Local CLI | `trn-dcfs57ne8m8bas4okmvg`, `trn-dcfs59fe8m8bas4okn00` |
| `gmail.search` | Local CLI | `trn-dcfs54ve8m8bas4okmug` |
| `notion.getPage` | Local CLI | `trn-dcfs53fe8m8bas4okmtg` |
| `notion.listBlocks` | Local CLI | `trn-dcfs53ve8m8bas4okmu0` |
| `notion.upsertByProperty` | Local CLI | `trn-dcfs4tfe8m8bas4okmsg`, `trn-dcfs50fe8m8bas4okmt0` |

## Published infrastructure packages on December 14, 2026

A clean PyPI install of HTTP 0.1.3 and Render 0.1.3
registered 22 tasks together. The local Render CLI provisioned a native
Node service twice. Both calls returned the same service and live deploy.
The binary download returned exactly four bytes (`00 01 80 ff`). We deleted
the service and project, confirmed repeat deletion and checked both were gone.

| Task | Successful local run IDs |
| --- | --- |
| `render.createProject` | `trn-dcfrvjne8m87nah3ldpg`, `trn-dcfrvjve8m87nah3ldq0`, `trn-dcfrvuve8m87uqnj2nlg`, `trn-dcfrvvfe8m87uqnj2nm0` |
| `render.provisionService` | `trn-dcfrvk7e8m87nah3ldqg`, `trn-dcfrvvne8m87uqnj2nmg` |
| `render.getService` | `trn-dcfrvtfe8m87nah3lds0`, `trn-dcfs00fe8m87uqnj2no0` |
| `render.getDeployDiagnostics` | `trn-dcfrvtne8m87nah3ldsg`, `trn-dcfs00ne8m87uqnj2nog` |
| `http.download` | `trn-dcfs01ve8m880q6ngnn0` |
| `render.deleteResource` | `trn-dcfs037e8m8826tvffng`, `trn-dcfs03fe8m8826tvffo0` |
| `render.deleteProject` | `trn-dcfs03ve8m8826tvffog`, `trn-dcfs047e8m8826tvffp0` |

## Infrastructure checks on December 14, 2026

Render Workflows ran 13 operations against disposable resources in the playground.
We tested Postgres and Key Value 0.1.2 at `668176d`. HTTP ran at `d3f875d` after
fixing binary corruption. The local Render CLI ran six control plane operations
with the native service fix at `d3f875d`. These two fixes were tested from source.
The original download converted four bytes into eight and the original native
service request received HTTP 400.

- A query containing a space reached the endpoint intact. Two linked pages returned three items in order.
- The four downloaded bytes matched the source, including two bytes invalid in UTF-8.
- A 202 response triggered a retry. The next attempt matched the ready flag and HTTP 200.
- A repeated migration did nothing. An upsert changed one row. A transaction committed both writes and a forced duplicate key rolled back the preceding update.
- The value read back correctly and disappeared after expiry.
- One of two contenders acquired the lock. The wrong token failed to release it. Reacquisition succeeded after expiry.
- Repeating native Node provisioning reused the project, service and live deploy. Diagnostics returned that deploy and ten log lines.
- Render rejected deletion of a nonempty project. After service removal, project deletion succeeded. Both repeat deletes reported the resource already missing.

We removed the test services, projects, database, Key Value instance and workflow
connection variables. The table shows one successful run per operation. Delete
IDs refer to the first successful deletion. The expected failures appear below.

| Task | Runner | Run ID |
| --- | --- | --- |
| `http.download` | Render | `trn-08t4gdcfrf8mensj000af88mg` |
| `http.paginate` | Render | `trn-08t4gdcfrf7tfd7bs73aabuh0` |
| `http.poll` | Render | `trn-08t4gdcfrf9dfd7bs73aabuhg` |
| `http.request` | Render | `trn-08t4gdcfrf6ngf9hg00as8mc0` |
| `kv.expire` | Render | `trn-08t4gdcfrapsr2ptg00dn9pq0` |
| `kv.get` | Render | `trn-08t4gdcfraqvgf9hg00as8m5g` |
| `kv.lock` | Render | `trn-08t4gdcfrav4r2ptg00dn9prg` |
| `kv.set` | Render | `trn-08t4gdcfrao4r2ptg00dn9pp0` |
| `kv.unlock` | Render | `trn-08t4gdcfravvgf9hg00as8m8g` |
| `postgres.migrate` | Render | `trn-08t4gdcfrap4r2ptg00dn9ppg` |
| `postgres.query` | Render | `trn-08t4gdcfrb07gf9hg00as8m90` |
| `postgres.transaction` | Render | `trn-08t4gdcfras7gf9hg00as8m6g` |
| `postgres.upsert` | Render | `trn-08t4gdcfraqmensj000af88cg` |
| `render.createProject` | Local CLI | `trn-dcfrdsfe8m84jnm2q59g` |
| `render.deleteProject` | Local CLI | `trn-dcfrfrfe8m86nk91gpd0` |
| `render.deleteResource` | Local CLI | `trn-dcfrfqve8m86nk91gpc0` |
| `render.getDeployDiagnostics` | Local CLI | `trn-dcfrdtne8m84jnm2q5c0` |
| `render.getService` | Local CLI | `trn-dcfrdtfe8m84jnm2q5bg` |
| `render.provisionService` | Local CLI | `trn-dcfrchfe8m83k3ronapg` |

- Expected failure of `postgres.transaction` in `trn-08t4gdcfrasvgf9hg00as8m70` after 4 attempts.
- Expected failure of `render.deleteProject` in `trn-dcfrfo7e8m86nk91gpbg` after 4 attempts.

## Issue triage checks on December 14, 2026

The hosted issue triage entry point ran individual tasks at `9c42be2` with GitHub
0.1.3 and LLM 0.1.3. GitHub returned four public issues from microsoft/vscode.
Fetching #353428 returned the matching number and URL. The hosted runner used SDK 1.14.0.
The local Render CLI 2.43.0 used SDK 1.0.1 for a real label write on a disposable issue. A separate read confirmed
the label, then we removed it and closed the issue.

OpenAI gpt-4o-mini classified a synthetic regression as a bug and summarized
the CSV export failure. Strict extraction returned exactly the expected three
fields and values (issue 42, CSV, HTTP 500). These checks cover separate tasks.

Slack 0.1.3 ran on the local Render CLI. A test transport forwarded the pack’s
Web API requests through an authenticated Slack connector. We checked both
message timestamps in channel history, added a reaction to the thread root and
matched it by emoji and timestamp. We removed both messages and the reaction.
This covers real Slack effects. It leaves bot authentication, delayed retries
and hosted delivery untested.

| Task | Runner | Run ID |
| --- | --- | --- |
| `github.applyLabels` | Local CLI | `trn-dcfqtkne8m85ime5uc8g` |
| `github.getIssue` | Render | `trn-08t4gdcfqtm7gf9hg00as8lv0` |
| `github.getIssue` | Local CLI | `trn-dcfqtl7e8m85ime5uc90` |
| `github.listNewIssues` | Render | `trn-08t4gdcfqtdla58i000bsgjug` |
| `llm.classify` | Render | `trn-08t4gdcfqtdmensj000af882g` |
| `llm.extractStrict` | Render | `trn-08t4gdcfqtm5a58i000bsgk00` |
| `llm.summarize` | Render | `trn-08t4gdcfqtm5a58i000bsgjvg` |
| `slack.addReaction` | Local CLI | `trn-dcfr15ne8m8cos34bth0` |
| `slack.awaitReaction` | Local CLI | `trn-dcfr17ne8m8cos34bthg` |
| `slack.openThread` | Local CLI | `trn-dcfr12fe8m8cos34btgg` |
| `slack.postMessage` | Local CLI | `trn-dcfr18ne8m8cos34bti0` |

## Hosted approval flow on December 10, 2026

Render run `frn-08t4gdcdcah6ensj000eh0l00` completed with one `slack.openThread` child, two reaction reads, one ten-second sleep and one `slack.postMessage` child. Submitting the same idempotency key returned the original run ID. Slack responses came from a fixture. The local Render runner also completed the same flow.

In task run `trn-08t4gdcdcah72qerg00ablljg`, the parent intentionally failed after its child finished. Its two attempts returned distinct child run IDs.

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
  as `trn-…`, returning
  `{"repo":"render-oss/sdk","issuesProcessed":0,"digestDelivered":false}`.
- Its GitHub child `trn-…` and Slack child
  `trn-…` both completed and reported the digest run as parent.
- `github.applyLabels` with an empty label list completed as
  `trn-…`, returning `{"issueNumber":1,"labels":[]}`.
- A controlled `limit:-1` failure (`trn-…`) produced four
  failed attempts, with approximately 1, 2, and 4-second retry waits. The CLI's
  top-level `retries` value remained zero; the attempt records provide the
  evidence. This proves local policy execution, not vendor recovery or replay.

Local run IDs are ephemeral and stop resolving when the dev server exits.
The tested commands are documented in the example README. These foundation
runs did not exercise real APIs; later live evidence appears below. Production
restart/replay and PyPI installation were unverified at this milestone. The
initial PyPI release and install verification are recorded below.

GitHub workflow authorization was granted on 2026-09-04. The prepared checks
are now in `.github/workflows/ci.yml`; the hosted matrix and release rehearsal
passed as recorded below.

## LLM and issue-triage verification on 2026-09-04

Python 3.12.12, Render SDK 1.0.1, CLI 2.22.0, OpenAI SDK 2.54.0.
Lint, formatting, typing, and 103 hermetic tests passed. All three sdists and
wheels built and installed independently and together outside the workspace.

The dev server registered all six tasks on port 8138. The final live input was
`[{"repo":"microsoft/vscode","maxIssues":1,"model":"openai/gpt-4o-mini","dryRun":true}]`.
GitHub and Slack credentials were unset; the OpenAI key was loaded from an
ignored env file. No labels were applied and no Slack message was sent.

- Parent `trn-…` completed with issuesProcessed=1,
  labelsApplied=0, dryRun=true, digestDelivered=false.
- Classify child `trn-…` returned bug for issue #334461,
  with 905 input tokens and 38 output tokens.
- Summarize child `trn-…` returned a digest with 79 input
  tokens and 85 output tokens. Both LLM children completed in one attempt.
- Initial empty repository reads exercised the no-issue path. The first nonempty
  run exposed SDK singleton-list unwrapping before any LLM request. ADR-0005
  records the fix; six regression cases exercise actual SDK serialization for
  zero, one, and two issues across both examples.

OpenAI is live-verified. Anthropic, Google/Gemini, gateways, Redis ledger writes,
and real Slack/GitHub writes have hermetic coverage only. The recorded cost
values are estimates from pinned price data, not a billing reconciliation.

## Hosted Render verification on 2026-09-04

Deployed commit `69e326b4fb77cd92778e364b1e7fd60a7fc3c772` to
`render-tasks-python-triage` in a Render test workspace, Oregon. The release reached ready
and registered all six tasks. Render built and installed the three distributions
from the repository with `pip install`; no PyPI publication was needed.

The OpenAI key was configured with explicit authorization. GitHub and Slack
credentials were not configured. Defaults are LLM_MODEL=openai/gpt-4o-mini,
TRIAGE_REPO=microsoft/vscode, TRIAGE_MAX_ISSUES=1, and DRY_RUN=true.
Automatic deploys are off; no schedule or webhook is configured.

At 11:45:59 UTC, the same one-issue dry-run input used locally started parent
`trn-…`. It completed at 11:46:12 UTC with:

```json
{"repo":"microsoft/vscode","issuesProcessed":1,"dryRun":true,"labelsApplied":0,"digestDelivered":false,"perIssue":[{"number":334469,"title":"Make Ctrl-P dirname/ focus dirname in Explorer","labels":["enhancement"]}]}
```

Each child completed in one attempt and reported that parent/root run:

| Task | Run |
| --- | --- |
| github.listNewIssues | trn-… |
| llm.classify | trn-… |
| llm.summarize | trn-… |
| slack.postMessage (console fallback) | trn-… |

The workflow's github.applyLabels run list was empty. This proves hosted package
installation, registration, child dispatch, GitHub reads, and live OpenAI calls.
It does not establish crash/restart replay or real Slack/GitHub write behavior.

## GitHub CI and release rehearsal on 2026-09-04

- [CI run 33870852159](https://github.com/render-lab/render-tasks-python/actions/runs/33870852159)
  passed on Ubuntu for Python 3.12, 3.13, and 3.14, including all 103 tests,
  lint, formatting, strict typing, and independent/combined distribution installs.
- [Release rehearsal 33870866442](https://github.com/render-lab/render-tasks-python/actions/runs/33870866442)
  passed the same three-version test matrix, built render-lab-tasks-llm 0.1.0,
  installed and verified that exact wheel, and uploaded its sdist/wheel as a
  GitHub artifact. The publish job was skipped because publish=false.
- All three packages' local artifacts passed the existing-artifact check. None
  contained env files. Workflow syntax passed actionlint 1.7.12.
- The pypi environment requires R4ph-t review and permits main deployments.
  Pending PyPI publishers, license selection, public-release authorization, and
  an actual registry upload remain outstanding. No PyPI authentication exchange
  or publication occurred during the rehearsal.

The runs emitted GitHub's Node 20 action deprecation annotation; the pinned
checkout/setup actions ran successfully under the runner's Node 24 fallback.

## Pending publisher correction

PyPI rejected reusing the same pending publisher identity for a second new project.
The earlier setup instructions incorrectly generalized existing-project behavior.
The release workflow now selects distinct environments: pypi for the GitHub pack,
pypi-slack for Slack, and pypi-llm for LLM. Each permits main and requires R4ph-t
review. The first GitHub pending publisher can stay unchanged. Workflow syntax
was validated with actionlint; no package was published to test this correction.

## Pending PyPI publishers registered on 2026-09-04

Verified the signed-in PyPI account R4ph_t's pending publisher table. The existing
GitHub pack entry was preserved; Slack and LLM were added through the browser.
All three target render-lab/render-tasks-python and publish.yml:

| Project | Environment |
| --- | --- |
| render-lab-tasks-github | pypi |
| render-lab-tasks-slack | pypi-slack |
| render-lab-tasks-llm | pypi-llm |

PyPI displayed each entry after submission. These are pending publishers only;
no registry upload, project creation, or OIDC exchange has been performed.
License selection and authorization for the first public release remain pending.

## MIT licensing on 2026-09-04

The user selected the TypeScript project's intended MIT license. Its
`docs/npm-publishing-plan.md` explicitly specifies MIT and copyright
"2026 Render Lab"; four TS package manifests also declare MIT, although the TS
repository has no root LICENSE file. The Python repository now includes the
standard MIT notice at the root and in each of the three package directories,
with license="MIT" and license-files=["LICENSE"] in package metadata.

All 103 tests, lint, formatting, and strict typing passed. All three source
archives contain the matching license notice. Wheels rebuilt from those sdists
passed independent and combined installs; the wheel checker now verifies the
MIT License-Expression and the embedded notice against the root LICENSE.
The first public release still requires authorization; nothing was uploaded.


## First PyPI release on 2026-09-04

The owner authorized public publication of all three MIT-licensed 0.1.0 packs.
The following workflows released commit `6edfc03f2dd9272307ade3b69ae7480f7ac7fd85`:

| Package | Successful release run | PyPI |
| --- | --- | --- |
| GitHub | [33871968639](https://github.com/render-lab/render-tasks-python/actions/runs/33871968639) | [0.1.0](https://pypi.org/project/render-lab-tasks-github/0.1.0/) |
| Slack | [33871974453](https://github.com/render-lab/render-tasks-python/actions/runs/33871974453) | [0.1.0](https://pypi.org/project/render-lab-tasks-slack/0.1.0/) |
| LLM | [33871980149](https://github.com/render-lab/render-tasks-python/actions/runs/33871980149) | [0.1.0](https://pypi.org/project/render-lab-tasks-llm/0.1.0/) |

Each run passed lint, formatting, types, and 103 tests on Python 3.12, 3.13,
and 3.14, then verified its built wheel in isolation. The exact wheel and sdist
were inspected for version and MIT notices before the environment gate was
approved under the owner's release authorization. All uploads succeeded through
Trusted Publishing; PyPI's SHA-256 values match all six reviewed artifacts.

A fresh Python 3.12 environment installed all three version pins directly from
`https://pypi.org/simple` with caching disabled. Dependency checks passed.
All 103 hermetic tests passed against these installed distributions, including
issue-triage composition and the real SDK's singleton-list regression tests.
Only tests, example code, and their configuration/fixtures were copied into
the verification directory; package source trees were absent. Import paths
resolved to site-packages and package roots remained registration-free.
This verification used fake vendor boundaries; the earlier hosted live run
remains the evidence for GitHub/OpenAI calls and durable task execution.


## Batch 1 ports on 2026-09-04

Implemented all 93 registered tasks across Cloudflare (7), Discord (8), Figma (8),
GitLab (10), HubSpot (10), Intercom (10), Jira (10), Linear (12), PagerDuty (9),
and Sentry (9). Including the five published starter tasks, 98/518 baseline tasks
are implemented. These ten packs and the supporting core subset are unpublished.

- Ruff, formatting, and strict mypy passed (192 source files).
- All 306 hermetic tests passed, including 123 shared TS fixture cases covering
  all 93 new tasks, lazy credentials, one-attempt failures, inert roots, complete
  registration, retry policy values, and incident composition.
- The fixture runner executed the pinned TypeScript source at
  `45f9c2d44bd28e01ae9813e0d2ff56ee6c533816` with fake HTTP/SDK boundaries.
  Python results matched; REST calls matched requests, and SDK-backed adapters
  matched recorded method arguments through reviewed HTTP/GraphQL translations.
- All 14 sdists and wheels built. Each wheel installed independently outside the
  workspace, using the built core wheel for dependent packs. Dependency checks,
  MIT notices, typing metadata, and inert root imports passed. Installing them
  together registered 98 tasks without collisions.
- Render CLI 2.22.0 registered the incident example's 37 tasks on local port 8139.
  `incidents.routeErrors` with `[{"sentryProject":"app","limit":0}]` completed in
  one attempt as `trn-…`, returning
  `{"dryRun":true,"issuesProcessed":0,"incidents":[]}`. The local server was stopped.
  This verifies local SDK startup/dispatch only; the zero limit makes no child or
  vendor calls. Four-pack child composition is covered by hermetic tests.

No live calls or new deployments/publications were made for this batch. All ten
vendors remain live-unverified. GitLab/Linear webhook subpaths and unneeded core
helpers remain unported, as recorded in parity.json. Pack READMEs document inherited
API limitations and the Jira attachment filename validation difference (ADR-0006).


A final edge-case pass added explicit-null query and whole-number float cases.
The shared HTTP helper now preserves TS string conversion for these query/path
values; Discord limits, GitLab numeric IDs, and Sentry line numbers use it too.
The 306-test suite and all 14 independent-wheel checks passed after this fix.

### Standards review

No findings. The independent review inspected adapters, wrappers, core,
registration, metadata, docs, fixtures, and the example against AGENTS.md and
ADRs 0001–0006. Commit structure and absence of co-author trailers were verified.

### Specification review

No actionable findings in the batch or the string-conversion follow-up. The
review compared all ten adapters with the TS source and checked SDK request
translations. Deferred supporting exports and absent live verification remain
explicitly documented; they are not claimed complete.

GitHub CI also passed on Python 3.12, 3.13, and 3.14 for final code commit
`57570f98359097290bc5603f8f11359862fe8e5b`:
[run 33874016224](https://github.com/render-lab/render-tasks-python/actions/runs/33874016224).
Each matrix job includes the full suite and independent-wheel checker.

## Batch-one API corrections and release preparation (2026-09-04)

ADR-0007 corrects Jira enhanced JQL search and Cloudflare ES module multipart
uploads. The original 123 TS fixture expectations still pass against the pinned
source; explicit Python overrides document intentional differences. The complete
suite has 323 hermetic tests, including current request format, zero/invalid Jira
limits, Unicode multipart content, and one-attempt upload failures. Ruff, format,
strict typing, and all 14 independent wheel installs plus combined 98-task
registration passed.

Core's HTTP client completed one unauthenticated live GET to
`https://api.github.com/repos/render-oss/sdk`, parsed JSON, and matched the expected
repository name. This verifies a real HTTP read, not vendor task packs, retries,
polling, or durable execution.

Created the test project `taskpack-test` and environment `testing`. No new service deployed yet. Batch vendor
credentials are missing locally; the read-check script reports them without
revealing secrets. Jira and Cloudflare live verification remains pending.

## Core 0.1.0 published (2026-09-04)

Release [33875605154](https://github.com/render-lab/render-tasks-python/actions/runs/33875605154)
succeeded at commit `2760593dc59955065939e29517a453c3a08d677a`. Python 3.12–3.14
checks passed, and the exact core sdist/wheel passed isolated installation before
upload through `pypi-core`. The first attempt, 33875350997, stopped before upload
because the artifact checker imported Render for a core-only release; f79b745
fixes that check without adding an SDK dependency to core.

Published wheel SHA-256: `eb487ba2531d18fecd6cfd591d0a0ea6bc3c185c2d6e95227623416b017dd3ec`.
Published sdist SHA-256: `c62367bf8ec123afd8340336dd01881334fb4a91eb660f911adf4db4318b03da`.

A fresh, cache-free PyPI install in an isolated Python 3.12 environment passed
all 17 core tests against the installed package. The Render SDK was absent.
PyPI JSON metadata confirmed both published artifact hashes match the reviewed
GitHub artifacts. The ten vendor packs remain unpublished and not live-verified.


## Batch 2 hermetic verification on 2026-09-04

HTTP, scrape, Contentful, Google Calendar, Google Drive, Gmail, Resend, Salesforce,
Sanity, and Strapi add 99 registered tasks. Total: 197 tasks, 23 task distributions
and one supporting core distribution. Core 0.1.1 adds OAuth and byte budgets and
is unreleased; published core 0.1.0 remains unchanged.

- 513 hermetic tests passed, including 115 independently executed TS fixtures for
  all 99 task names, request mapping, source retry policies, and boundary cases.
- The previous 123 TS fixtures still match their pinned source.
- Lint/format and strict typing passed (433 Python files / 356 typed source files).
- All 24 sdists/wheels built and installed independently; combined installation
  registered 197 tasks without collisions.
- Meeting preparation composes Calendar + Drive + Gmail, defaults to read-only
  dry run, and has six hermetic dispatch/registration tests.

No real vendor request, local CLI run, deployment, or PyPI publication was made
for this batch. These checks do not establish Google scopes, live token refresh,
mail delivery, CMS revisions, bulk-job lifecycle, or hosted durability. Those
remain unchecked in issue #1 and the TS companion issue #26. All future new
test services belong to taskpack-test/testing.

The final standards/spec review identified and fixed OAuth cancellation ownership,
non-finite JSON parsing, numeric equality in HTTP poll predicates, and normalized
host comparison in scraping. Regression cases cover each fix.

## Batch 3 hermetic verification on 2026-09-04

Braintrust, Datadog, Exa, Firecrawl, LangSmith, LaunchDarkly, PostHog, WorkOS,
Zendesk, and Shopify add 119 registered tasks. Total: 316/518 tasks across 33 task
packs and one core distribution. Batch-three packages and core 0.1.1 are unreleased.

- 731 hermetic tests passed, including 171 shared TS scenarios for all 119 new
  tasks and 42 batch-three registry, credential, retry, streaming, and edge checks.
- Strict typing passed for 536 source files; lint and formatting passed.
- All 34 sdists/wheels built and installed independently and together. Combined
  installation registered 316 tasks without collisions.
- Release check has five hermetic tests for Braintrust/LangSmith gates followed
  by LaunchDarkly state reading. It does not write flags or start evaluations.
- ADR-0010 records intentional Firecrawl cursor and LangSmith corrections.

No real vendor request, CLI run, deployment, or publication was performed for this
batch. Shopify API compatibility/replay, LangSmith route aliases/review pagination,
Firecrawl page slicing, permissions, and terminal errors under durable retry remain
in the linked backlogs. Future new test services belong to taskpack-test/testing.

Final standards/spec review corrected the proposal's coverage count and Exa's
implicit search-content and answer request defaults. A no-network check now
executes the installed exa-js request builders against all 16 HTTP translation
fixtures; the default-content regression failed before the fix and passes after it.

## Batch 4 database checkpoint on 2026-09-04 (3 of 10 packs)

Render Key Value, Render Postgres, and Snowflake add 27 registered tasks. The
supporting media-contract distribution is implemented for upcoming media packs.
Current inventory: **343/518 tasks, 36 task packs and two supporting distributions**.
Browserbase, Cloudinary, E2B, ElevenLabs, Pinecone, Render, and Replicate remain
unported; this checkpoint does not complete batch four.

- 833 hermetic tests pass, including 60 fixtures independently executed against
  pinned TS source: 15 KV, 21 Postgres, 24 Snowflake scenarios covering all 27 names.
- Actual redis-py encoding checks prove whole-number floats serialize as integer
  command arguments. Psycopg Transformer checks cover JSON objects in SQL arrays.
  HTTPX request inspection verifies Snowflake's statement-window read timeout.
- Strict typing passes for 584 source files; lint/format passes for 689 files.
- All 38 sdists/wheels build, install independently, and compose 343 tasks.
- Data health has three hermetic tests for durable child reads and failure handling.
- Media validation covers the 1 MiB boundary, dishonest sizes, strict base64,
  HTTPS URLs, secret-free URL errors, and registration-free import.
- ADRs 0011/0012 document media validation and database adapter differences.

The two-axis review found stale coverage docs, Redis integral-float encoding,
nested JSON-array adaptation, and a Snowflake timeout shorter than its synchronous
window. All were corrected; targeted re-review found no remaining blocking defects.

No real Redis, Postgres, Snowflake, or media-service calls, CLI runs, deployments,
or PyPI publication were performed for this checkpoint. Failure recovery, TLS,
concurrent locks/migrations, pgvector permissions, Snowflake deduplication and
result bounds remain in Python issue #1 and TS issue #26. Any future new test
services must belong to taskpack-test/testing.

## Full pinned-source port on 2026-09-04

This supersedes the partial batch-four checkpoint above. All **518 registered
tasks** are implemented across **47 task packs**, with **four supporting
packages** and all **23 vendor webhook adapters**. The [package inventory](package-inventory.md)
and parity.json describe the complete source checkout.

- 1,366 hermetic tests pass; no network or vendor credentials are required.
- All 728 task scenarios were re-executed against the actual pinned TS source.
  Real SDK request builders are exercised where documented in the fixture README.
- All 195 webhook vectors match the actual TS adapters; 219 Python webhook tests
  also cover lazy credentials and fresh-process registration-free imports.
- Strict typing passes for 862 source files; lint and formatting pass.
- All 51 sdists/wheels build and install independently. Each wheel's webhook
  subpath is imported before Render, and the combined installation registers
  exactly 518 tasks without collisions.
- Trigger tests verify streamed byte caps before signature checks, bearer auth,
  JSON argument mapping, bounded waits, and SSE cleanup on every exit path.
  Test-utils verifies recursive synchronous/asynchronous task execution.
- Expanded GitHub, Slack, and LLM source versions are 0.1.1. Agent requires the
  expanded LLM minimum; webhook consumers require core 0.1.1 and triggers 0.1.0.
  Existing published 0.1.0 releases remain unchanged.

Independent standards and spec reviews found and resolved uncertain GitHub
creation recovery, Agent null defaults, missing embedding usage, nonfinite
structured output, typed contracts, bounded media output, and standalone
installation dependency floors. Final reviews reported no actionable findings.
ADRs 0013–0021 record the non-obvious implementation choices and deviations.

No additional live vendor operation, CLI run, deployment, or PyPI publication was
performed to complete these ports. Live compatibility, permissions, webhook
delivery/replay, media handoffs, and hosted durability remain unchecked in
[Python issue #1](https://github.com/render-lab/render-tasks-python/issues/1) and
[TS issue #26](https://github.com/render-lab/render-tasks/issues/26). The earlier
recorded GitHub/OpenAI evidence remains limited to its original paths.


## Core and complete LLM 0.1.1 published (2026-09-07)

[Release run 34106216926](https://github.com/render-lab/render-tasks-python/actions/runs/34106216926)
published core and LLM 0.1.1 from `a9ceb42f0f6c577e8b0f775f2342d4ce531e7696`.
Both used their existing PyPI trusted publishers and normal required environment
review. The workflow passed lint, formatting, type checking, and **1,372 tests**
on Python 3.12, 3.13, and 3.14. It verified all 51 built wheels independently and
all 518 tasks together before publishing the selected two distributions.

The four public wheel/sdist SHA-256 values match the exact checked artifacts;
[the release manifest](releases/core-llm-0.1.1.json) records their hashes and source
commit. A clean, cache-free PyPI installation outside the checkout passed **112
core/LLM tests**, including executed TypeScript LLM fixtures, with vendor network
access disabled. Dependency checks passed and all 13 LLM tasks registered.

The other 49 planned releases remain pending. GitHub and Slack already have
publishers but depend on the unpublished triggers package; the other 47 require
[new publisher/environment bindings](release-publishers.md). Automatic approval
review requested explicit authorization for those new publishing delegations;
none of the 47 bindings has been added. Existing live-verification gaps remain
unchanged: package installation and hermetic tests do not prove vendor behavior.
