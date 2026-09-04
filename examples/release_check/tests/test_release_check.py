import pytest

from examples.release_check.main import app, check_release

INPUT = {
    "braintrustExperimentId": "bt",
    "langsmithExperimentId": "ls",
    "scoreKey": "quality",
    "minimumScore": 0.8,
    "projectKey": "p",
    "flagKey": "f",
    "environmentKey": "test",
}


class Context:
    def __init__(self, fail=None, missing=False):
        self.calls = []
        self.fail = fail
        self.missing = missing

    async def run(self, task, input):
        self.calls.append((task.name, input))
        if task.name == self.fail:
            raise ValueError("Release gate failed")
        if task.name == "launchdarkly.getFlag":
            return {
                "key": "f",
                "environments": {} if self.missing else {"test": {"on": False, "version": 3}},
            }
        return {"passed": True}


async def test_three_durable_reads_and_no_flag_write():
    ctx = Context()
    result = await check_release.func(ctx, INPUT)
    assert [name for name, _ in ctx.calls] == [
        "braintrust.gateExperiment",
        "langsmith.gateExperiment",
        "launchdarkly.getFlag",
    ]
    assert result == {"evaluationsPassed": True, "flagKey": "f", "enabled": False, "version": 3}
    assert ctx.calls[0][1]["thresholds"] == {"minimumScores": {"quality": 0.8}}


@pytest.mark.parametrize(
    "failure,count", [("braintrust.gateExperiment", 1), ("langsmith.gateExperiment", 2)]
)
async def test_failed_gate_stops_following_tasks(failure, count):
    ctx = Context(failure)
    with pytest.raises(ValueError, match="gate failed"):
        await check_release.func(ctx, INPUT)
    assert len(ctx.calls) == count


async def test_missing_environment_is_not_reported_as_disabled():
    with pytest.raises(ValueError, match="environment does not exist"):
        await check_release.func(Context(missing=True), INPUT)


def test_registration():
    assert len(app._registry.get_task_names()) == 37
