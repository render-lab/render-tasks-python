import pytest


@pytest.fixture(autouse=True)
def isolated_credentials(monkeypatch):
    for name in (
        "GITHUB_TOKEN",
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
