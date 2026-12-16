"""Cross-check public verification evidence with the registered inventory."""

import json
from datetime import UTC, date, datetime
from pathlib import Path


def test_verification_matches_parity() -> None:
    manifest = json.loads((Path(__file__).parents[1] / "parity.json").read_text())
    tasks = {
        name: task["liveVerification"]
        for pack in manifest["packages"]
        for name, task in pack["tasks"].items()
    }
    verification = manifest["verification"]
    assert verification["schemaVersion"] == 1
    expected = dict.fromkeys(tasks, "not-run")
    for check in verification["checks"]:
        assert set(check) == {"kind", "tasks", "recordedAt", "evidence"}
        kind = check["kind"]
        assert kind in {"live", "hosted-live", "hosted-fixture"}
        recorded = date.fromisoformat(check["recordedAt"])
        assert recorded.isoformat() == check["recordedAt"]
        assert recorded <= datetime.now(UTC).date()
        assert isinstance(check["evidence"], str) and check["evidence"].strip()
        names = check["tasks"]
        assert isinstance(names, list) and names and len(names) == len(set(names))
        for name in names:
            assert name in tasks, name
            if kind == "hosted-live" or (kind == "live" and expected[name] == "not-run"):
                expected[name] = kind
    assert tasks == expected


def test_verification_notices_match_python_evidence() -> None:
    from scripts.verification_readmes import update

    assert not update(write=False), "Run python scripts/verification_readmes.py"
