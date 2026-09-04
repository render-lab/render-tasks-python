# Porting batches

Requested on 2026-09-04: port the remaining task packs in batches of ten.
The baseline stays at TypeScript commit
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`.

| Batch | Packs | Status |
| --- | --- | --- |
| 1 | Cloudflare, Discord, Figma, GitLab, HubSpot, Intercom, Jira, Linear, PagerDuty, Sentry | Implemented; live vendor checks pending; core 0.1.0 published |
| 2 | HTTP, scrape, Contentful, GCal, GDrive, Gmail, Resend, Salesforce, Sanity, Strapi | Implemented; 99 tasks; live checks pending; core 0.1.1 unreleased |
| 3 | Braintrust, Datadog, Exa, Firecrawl, LangSmith, LaunchDarkly, PostHog, WorkOS, Zendesk, Shopify | Implemented; 119 tasks; live checks pending; unpublished |
| 4 | Browserbase, Cloudinary, E2B, ElevenLabs, Pinecone, Render, Render KV, Render Postgres, Replicate, Snowflake | In progress: Render KV, Render Postgres, Snowflake implemented (27 tasks); seven packs remain |
| 5 | Agent, Notion, Stripe, Twilio | Planned (four remaining new task packs) |

GitHub, Slack, and LLM are already published starter subsets. Completing their
remaining tasks is tracked separately; publishing them did not establish full
package parity. Supporting core, media-contract, triggers, and test-utils are
ported where consumers need them and do not count toward ten task packs.

Each batch ports the full registered task surface of its selected packs. Read
both raw implementations and real adapters, preserve JSON field names and retry
policies, and test every task claimed implemented. Record inherited limitations
and intentional deviations. Batch 1 adds the HTTP and polling portion of core;
other core capabilities stay explicitly unported until needed.

For each batch: verify typed inputs/results, lazy credentials, injected adapters,
network-free contract tests, combined registration, independent distributions,
and a composition example. Record hermetic and live evidence separately. Commit
in small logical chunks with no co-author trailers. New releases follow verified
implementation and explicit publication authorization; no placeholder uploads.
