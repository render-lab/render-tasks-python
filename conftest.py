import pytest


@pytest.fixture(autouse=True)
def isolated_credentials(monkeypatch):
    for name in (
        "GITHUB_TOKEN",
        "CLOUDFLARE_API_TOKEN",
        "DISCORD_BOT_TOKEN",
        "FIGMA_TOKEN",
        "GITLAB_TOKEN",
        "HUBSPOT_ACCESS_TOKEN",
        "INTERCOM_ACCESS_TOKEN",
        "JIRA_API_TOKEN",
        "LINEAR_API_KEY",
        "PAGERDUTY_ROUTING_KEY",
        "PAGERDUTY_API_TOKEN",
        "SENTRY_AUTH_TOKEN",
        "CLOUDFLARE_ZONE_ID",
        "CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_KV_NAMESPACE_ID",
        "JIRA_BASE_URL",
        "JIRA_EMAIL",
        "PAGERDUTY_FROM_EMAIL",
        "SENTRY_ORG",
        "GITLAB_URL",
        "SENTRY_HOST",
        "SLACK_BOT_TOKEN",
        "SLACK_WEBHOOK_URL",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_GENERATIVE_AI_API_KEY",
        "LLM_API_KEY",
        "LLM_BASE_URL",
        "LLM_MODEL",
        "LLM_PRICING",
        "REDIS_URL",
        "LLM_COST_LEDGER_TTL_SECONDS",
        "TRIAGE_REPO",
        "TRIAGE_SINCE",
        "TRIAGE_MAX_LABELS",
        "TRIAGE_MAX_ISSUES",
        "DRY_RUN",
        "SLACK_CHANNEL",
    ):
        monkeypatch.delenv(name, raising=False)


class LeafContext:
    async def run(self, task, *args, **kwargs):
        raise AssertionError(f"Unexpected child task: {task.name}")


@pytest.fixture
def ctx():
    return LeafContext()
