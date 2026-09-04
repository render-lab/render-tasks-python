"""Read-only health probes composed as separately observable durable tasks."""

from typing import TypedDict

from render import TaskContext, Workflows
from render_lab_tasks_render_kv.tasks import app as kv_app
from render_lab_tasks_render_kv.tasks import get
from render_lab_tasks_render_postgres.tasks import app as postgres_app
from render_lab_tasks_render_postgres.tasks import query as postgres_query
from render_lab_tasks_snowflake.tasks import app as snowflake_app
from render_lab_tasks_snowflake.tasks import query as snowflake_query

app = Workflows.from_workflows(kv_app, postgres_app, snowflake_app)


class HealthInput(TypedDict):
    key: str
    requestId: str


class HealthResult(TypedDict):
    keyPresent: bool
    postgresReady: bool
    snowflakeReady: bool


@app.task(name="data.health")
async def health(ctx: TaskContext, input: HealthInput) -> HealthResult:
    key = await ctx.run(get, {"key": input["key"]})
    postgres = await ctx.run(postgres_query, {"sql": "SELECT 1 AS ready"})
    snowflake = await ctx.run(
        snowflake_query,
        {"statement": "SELECT 1 AS ready", "requestId": input["requestId"], "maxRows": 1},
    )
    return {
        "keyPresent": key["value"] is not None,
        "postgresReady": bool(postgres["rows"] and postgres["rows"][0].get("ready") == 1),
        "snowflakeReady": snowflake["rows"] == [["1"]],
    }


if __name__ == "__main__":
    app.start()
