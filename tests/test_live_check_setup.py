import importlib

from scripts.verify_batch_live import CHECKS, prepare, verify


def test_every_batch_pack_has_one_read_check():
    assert len(CHECKS) == 10
    assert all(c.operation.startswith(("list_", "get_", "search_", "jql")) for c in CHECKS.values())
    for pack, check in CHECKS.items():
        assert callable(
            getattr(
                importlib.import_module(f"render_lab_tasks_{pack}.tasks"), check.operation + "_impl"
            )
        )


async def test_missing_credentials_are_blocked_before_import_or_request(monkeypatch):
    def fail(*args):
        raise AssertionError("No vendor import expected")

    monkeypatch.setattr(importlib, "import_module", fail)
    result = await verify("jira", run=True, env={})
    assert result["status"] == "blocked"
    assert "JIRA_API_TOKEN" in result["missing"]


async def test_readiness_check_does_not_call_vendor(monkeypatch):
    def fail(*args):
        raise AssertionError("No vendor import expected")

    monkeypatch.setattr(importlib, "import_module", fail)
    result = await verify("linear", run=False, env={"LINEAR_API_KEY": "secret-not-for-output"})
    assert result["status"] == "configured-not-run"
    assert "secret-not-for-output" not in str(result)


def test_jira_read_check_uses_explicit_query_and_positive_limit():
    data, missing = prepare("jira", {"TASKPACK_JIRA_JQL": "project=TEST"})
    assert data == {"jql": "project=TEST", "limit": 1}
    assert "JIRA_API_TOKEN" in missing
