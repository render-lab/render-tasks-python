from uuid import uuid4

from render import TaskContext

from ._app import app
from .retry import LLM_RETRY
from .types import CostLedger


async def open_cost_ledger_impl(ctx: TaskContext) -> CostLedger:
    return {"ledgerId": str(uuid4())}


@app.task(name="llm.openCostLedger", retry=LLM_RETRY)
async def open_cost_ledger(ctx: TaskContext) -> CostLedger:
    return await open_cost_ledger_impl(ctx)
