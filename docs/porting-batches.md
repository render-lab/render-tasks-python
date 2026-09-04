# Porting batches

Requested on 2026-09-04: port the remaining task packs in batches of ten.
The baseline stays at TypeScript commit
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`.

| Batch | Packs | Status |
| --- | --- | --- |
| 1 | Cloudflare, Discord, Figma, GitLab, HubSpot, Intercom, Jira, Linear, PagerDuty, Sentry | Implemented; live vendor checks pending; core 0.1.0 published |
| 2 | HTTP, scrape, Contentful, GCal, GDrive, Gmail, Resend, Salesforce, Sanity, Strapi | Implemented; 99 tasks; live checks pending; core 0.1.1 unreleased |
| 3 | Braintrust, Datadog, Exa, Firecrawl, LangSmith, LaunchDarkly, PostHog, WorkOS, Zendesk, Shopify | Implemented; 119 tasks; live checks pending; unpublished |
| 4 | Browserbase, Cloudinary, E2B, ElevenLabs, Pinecone, Render, Render KV, Render Postgres, Replicate, Snowflake | Implemented; full ten-pack task surface; live checks pending; unpublished |
| 5 | Agent, Notion, Stripe, Twilio | Implemented; Agent, Notion, Stripe, and Twilio complete; unpublished |

GitHub, Slack, and LLM starter subsets were published at 0.1.0. Their complete
source versions are now 0.1.1, unreleased. All 518 task names in the pinned TS
reference are implemented across 47 packs. Core, media-contract, triggers, and
test-utils bring the inventory to 51 distributions. All 23 vendor webhook
subpaths are ported. See [the inventory](package-inventory.md).

Each batch ports the full registered task surface of its selected packs. Read
both raw implementations and real adapters, preserve JSON field names and retry
policies, and test every task claimed implemented. Record inherited limitations
and intentional deviations. Core now includes the HTTP, bounded-body, OAuth, polling, and explicit retry
mechanisms needed for the complete port.

For each batch: verify typed inputs/results, lazy credentials, injected adapters,
network-free contract tests, combined registration, independent distributions,
and a composition example. Record hermetic and live evidence separately. Commit
in small logical chunks with no co-author trailers. New releases follow verified
implementation and explicit publication authorization; no placeholder uploads.
