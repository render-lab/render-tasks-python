# New package publisher configuration

Requested release: all Python packages, 2026-09-07. Publisher setup approved and completed on 2026-09-09.

Each row grants PyPI publishing authority only to GitHub owner `render-lab`,
repository `render-tasks-python`, workflow file `publish.yml`, using the exact
GitHub environment in that row. The GitHub environments restrict deployments
to `main` and require review by `R4ph-t`, matching the four existing environments.
No PyPI API token is created and existing publisher permissions are unchanged.

Status: all 47 bindings are active. [Release run 34339889986](https://github.com/render-lab/render-tasks-python/actions/runs/34339889986) published all 47 distributions at version 0.1.0.

| PyPI project | GitHub environment |
| --- | --- |
| `render-lab-test-utils` | `pypi-test-utils` |
| `render-lab-triggers` | `pypi-triggers` |
| `render-lab-media-contract` | `pypi-media-contract` |
| `render-lab-tasks-agent` | `pypi-agent` |
| `render-lab-tasks-braintrust` | `pypi-braintrust` |
| `render-lab-tasks-browserbase` | `pypi-browserbase` |
| `render-lab-tasks-cloudflare` | `pypi-cloudflare` |
| `render-lab-tasks-contentful` | `pypi-contentful` |
| `render-lab-tasks-datadog` | `pypi-datadog` |
| `render-lab-tasks-discord` | `pypi-discord` |
| `render-lab-tasks-e2b` | `pypi-e2b` |
| `render-lab-tasks-exa` | `pypi-exa` |
| `render-lab-tasks-figma` | `pypi-figma` |
| `render-lab-tasks-firecrawl` | `pypi-firecrawl` |
| `render-lab-tasks-gcal` | `pypi-gcal` |
| `render-lab-tasks-gdrive` | `pypi-gdrive` |
| `render-lab-tasks-gitlab` | `pypi-gitlab` |
| `render-lab-tasks-gmail` | `pypi-gmail` |
| `render-lab-tasks-http` | `pypi-http` |
| `render-lab-tasks-hubspot` | `pypi-hubspot` |
| `render-lab-tasks-intercom` | `pypi-intercom` |
| `render-lab-tasks-jira` | `pypi-jira` |
| `render-lab-tasks-langsmith` | `pypi-langsmith` |
| `render-lab-tasks-launchdarkly` | `pypi-launchdarkly` |
| `render-lab-tasks-linear` | `pypi-linear` |
| `render-lab-tasks-notion` | `pypi-notion` |
| `render-lab-tasks-pagerduty` | `pypi-pagerduty` |
| `render-lab-tasks-pinecone` | `pypi-pinecone` |
| `render-lab-tasks-posthog` | `pypi-posthog` |
| `render-lab-tasks-render` | `pypi-render` |
| `render-lab-tasks-render-kv` | `pypi-render-kv` |
| `render-lab-tasks-render-postgres` | `pypi-render-postgres` |
| `render-lab-tasks-resend` | `pypi-resend` |
| `render-lab-tasks-salesforce` | `pypi-salesforce` |
| `render-lab-tasks-sanity` | `pypi-sanity` |
| `render-lab-tasks-scrape` | `pypi-scrape` |
| `render-lab-tasks-sentry` | `pypi-sentry` |
| `render-lab-tasks-shopify` | `pypi-shopify` |
| `render-lab-tasks-snowflake` | `pypi-snowflake` |
| `render-lab-tasks-strapi` | `pypi-strapi` |
| `render-lab-tasks-stripe` | `pypi-stripe` |
| `render-lab-tasks-twilio` | `pypi-twilio` |
| `render-lab-tasks-workos` | `pypi-workos` |
| `render-lab-tasks-zendesk` | `pypi-zendesk` |
| `render-lab-tasks-cloudinary` | `pypi-cloudinary` |
| `render-lab-tasks-elevenlabs` | `pypi-elevenlabs` |
| `render-lab-tasks-replicate` | `pypi-replicate` |

PyPI limited this account to three pending publishers at once. First publication
converted each pending publisher to an active one, freeing a slot for the next
package. The release proceeded in groups of up to three without weakening the
main-only branch restriction or required environment review.
