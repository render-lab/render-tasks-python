import pytest

from examples.meeting_prep.main import app, prepare_briefing

INPUT = {
    "timeMin": "2026-09-04T00:00:00Z",
    "timeMax": "2026-09-05T00:00:00Z",
    "driveQuery": "name contains 'brief'",
}


@pytest.mark.parametrize("singleton", [False, True])
@pytest.mark.parametrize("dry_run", [False, True])
async def test_composes_calendar_drive_and_optional_draft(singleton, dry_run):
    class Context:
        calls = []

        async def run(self, task, input):
            self.calls.append((task.name, input))
            if task.name == "gcal.listEvents":
                row = {"start": "tomorrow", "summary": "Planning"}
                return row if singleton else [row]
            if task.name == "gdrive.search":
                row = {"name": "Brief", "webViewLink": "https://drive.example.test/f"}
                return row if singleton else [row]
            assert task.name == "gmail.draft"
            assert "Planning" in input["body"] and "https://drive.example.test/f" in input["body"]
            return {"draftId": "d1"}

    ctx = Context()
    result = await prepare_briefing.func(ctx, {**INPUT, "dryRun": dry_run, "to": "me@example.test"})
    assert result["events"] == result["files"] == 1
    assert len(ctx.calls) == (2 if dry_run else 3)
    assert ("draftId" in result) is not dry_run


async def test_invalid_live_input_fails_before_children():
    with pytest.raises(ValueError, match="to is required"):
        await prepare_briefing.func(None, {**INPUT, "dryRun": False})


def test_composed_registration():
    assert len(app._registry.get_task_names()) == 36
