# Python package inventory

All 51 source packages are represented: 47 task packs, four supporting packages,
518 registered tasks, and 23 registration-free webhook adapters. This describes
the source checkout; most distributions are not published or live-verified.
Core and LLM 0.1.1 are published and match the source versions below. GitHub and
Slack remain on their starter 0.1.0 releases; the other 47 distributions await
[publisher configuration](release-publishers.md).

Pinned TS source: `45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`. See [parity.json](../parity.json)
for task-level status and [verification](verification-tracker.md) for evidence.

| Distribution | Version in source | Tasks | Webhook adapter |
| --- | --- | ---: | --- |
| [render-lab-media-contract](../packages/media-contract/README.md) | 0.1.0 | 0 | — |
| [render-lab-tasks-agent](../packages/tasks-agent/README.md) | 0.1.0 | 8 | — |
| [render-lab-tasks-braintrust](../packages/tasks-braintrust/README.md) | 0.1.0 | 12 | — |
| [render-lab-tasks-browserbase](../packages/tasks-browserbase/README.md) | 0.1.0 | 12 | — |
| [render-lab-tasks-cloudflare](../packages/tasks-cloudflare/README.md) | 0.1.0 | 7 | — |
| [render-lab-tasks-cloudinary](../packages/tasks-cloudinary/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-contentful](../packages/tasks-contentful/README.md) | 0.1.0 | 11 | Yes |
| [render-lab-tasks-core](../packages/tasks-core/README.md) | 0.1.1 | 0 | — |
| [render-lab-tasks-datadog](../packages/tasks-datadog/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-discord](../packages/tasks-discord/README.md) | 0.1.0 | 8 | — |
| [render-lab-tasks-e2b](../packages/tasks-e2b/README.md) | 0.1.0 | 12 | — |
| [render-lab-tasks-elevenlabs](../packages/tasks-elevenlabs/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-exa](../packages/tasks-exa/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-figma](../packages/tasks-figma/README.md) | 0.1.0 | 8 | — |
| [render-lab-tasks-firecrawl](../packages/tasks-firecrawl/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-gcal](../packages/tasks-gcal/README.md) | 0.1.0 | 9 | — |
| [render-lab-tasks-gdrive](../packages/tasks-gdrive/README.md) | 0.1.0 | 10 | — |
| [render-lab-tasks-github](../packages/tasks-github/README.md) | 0.1.1 | 26 | Yes |
| [render-lab-tasks-gitlab](../packages/tasks-gitlab/README.md) | 0.1.0 | 10 | Yes |
| [render-lab-tasks-gmail](../packages/tasks-gmail/README.md) | 0.1.0 | 16 | — |
| [render-lab-tasks-http](../packages/tasks-http/README.md) | 0.1.0 | 6 | — |
| [render-lab-tasks-hubspot](../packages/tasks-hubspot/README.md) | 0.1.0 | 10 | — |
| [render-lab-tasks-intercom](../packages/tasks-intercom/README.md) | 0.1.0 | 10 | Yes |
| [render-lab-tasks-jira](../packages/tasks-jira/README.md) | 0.1.0 | 10 | — |
| [render-lab-tasks-langsmith](../packages/tasks-langsmith/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-launchdarkly](../packages/tasks-launchdarkly/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-linear](../packages/tasks-linear/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-llm](../packages/tasks-llm/README.md) | 0.1.1 | 13 | — |
| [render-lab-tasks-notion](../packages/tasks-notion/README.md) | 0.1.0 | 14 | — |
| [render-lab-tasks-pagerduty](../packages/tasks-pagerduty/README.md) | 0.1.0 | 9 | Yes |
| [render-lab-tasks-pinecone](../packages/tasks-pinecone/README.md) | 0.1.0 | 12 | — |
| [render-lab-tasks-posthog](../packages/tasks-posthog/README.md) | 0.1.0 | 12 | — |
| [render-lab-tasks-render](../packages/tasks-render/README.md) | 0.1.0 | 15 | — |
| [render-lab-tasks-render-kv](../packages/tasks-render-kv/README.md) | 0.1.0 | 9 | — |
| [render-lab-tasks-render-postgres](../packages/tasks-render-postgres/README.md) | 0.1.0 | 9 | — |
| [render-lab-tasks-replicate](../packages/tasks-replicate/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-resend](../packages/tasks-resend/README.md) | 0.1.0 | 10 | — |
| [render-lab-tasks-salesforce](../packages/tasks-salesforce/README.md) | 0.1.0 | 12 | — |
| [render-lab-tasks-sanity](../packages/tasks-sanity/README.md) | 0.1.0 | 10 | Yes |
| [render-lab-tasks-scrape](../packages/tasks-scrape/README.md) | 0.1.0 | 7 | — |
| [render-lab-tasks-sentry](../packages/tasks-sentry/README.md) | 0.1.0 | 9 | Yes |
| [render-lab-tasks-shopify](../packages/tasks-shopify/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-slack](../packages/tasks-slack/README.md) | 0.1.1 | 10 | Yes |
| [render-lab-tasks-snowflake](../packages/tasks-snowflake/README.md) | 0.1.0 | 9 | — |
| [render-lab-tasks-strapi](../packages/tasks-strapi/README.md) | 0.1.0 | 8 | Yes |
| [render-lab-tasks-stripe](../packages/tasks-stripe/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-twilio](../packages/tasks-twilio/README.md) | 0.1.0 | 10 | Yes |
| [render-lab-tasks-workos](../packages/tasks-workos/README.md) | 0.1.0 | 12 | Yes |
| [render-lab-tasks-zendesk](../packages/tasks-zendesk/README.md) | 0.1.0 | 11 | Yes |
| [render-lab-test-utils](../packages/test-utils/README.md) | 0.1.0 | 0 | — |
| [render-lab-triggers](../packages/triggers/README.md) | 0.1.0 | 0 | — |
