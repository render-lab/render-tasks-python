import pytest


@pytest.fixture(autouse=True)
def isolated_credentials(monkeypatch):
    for name in ("GITHUB_TOKEN", "SLACK_BOT_TOKEN", "SLACK_WEBHOOK_URL"):
        monkeypatch.delenv(name, raising=False)


class LeafContext:
    async def run(self, task, *args, **kwargs):
        raise AssertionError(f"Unexpected child task: {task.name}")


@pytest.fixture
def ctx():
    return LeafContext()
