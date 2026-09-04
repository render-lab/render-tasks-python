"""Check evaluation thresholds and read flag state before a release decision."""

from typing import TypedDict

from render import TaskContext, Workflows
from render_lab_tasks_braintrust.tasks import app as braintrust_app
from render_lab_tasks_braintrust.tasks import gate_experiment as braintrust_gate
from render_lab_tasks_langsmith.tasks import app as langsmith_app
from render_lab_tasks_langsmith.tasks import gate_experiment as langsmith_gate
from render_lab_tasks_launchdarkly.tasks import app as launchdarkly_app
from render_lab_tasks_launchdarkly.tasks import get_flag

app = Workflows.from_workflows(braintrust_app, langsmith_app, launchdarkly_app)


class ReleaseCheckInput(TypedDict):
    braintrustExperimentId: str
    langsmithExperimentId: str
    scoreKey: str
    minimumScore: float
    projectKey: str
    flagKey: str
    environmentKey: str


class ReleaseCheckResult(TypedDict):
    evaluationsPassed: bool
    flagKey: str
    enabled: bool
    version: float


@app.task(name="release.check")
async def check_release(ctx: TaskContext, input: ReleaseCheckInput) -> ReleaseCheckResult:
    await ctx.run(
        braintrust_gate,
        {
            "experimentId": input["braintrustExperimentId"],
            "thresholds": {"minimumScores": {input["scoreKey"]: input["minimumScore"]}},
        },
    )
    await ctx.run(
        langsmith_gate,
        {
            "experimentId": input["langsmithExperimentId"],
            "thresholds": {"minimumScores": {input["scoreKey"]: input["minimumScore"]}},
        },
    )
    flag = await ctx.run(get_flag, {"projectKey": input["projectKey"], "flagKey": input["flagKey"]})
    environment = flag["environments"].get(input["environmentKey"])
    if environment is None:
        raise ValueError("The requested flag environment does not exist")
    return {
        "evaluationsPassed": True,
        "flagKey": flag["key"],
        "enabled": environment["on"],
        "version": environment["version"],
    }


if __name__ == "__main__":
    app.start()
