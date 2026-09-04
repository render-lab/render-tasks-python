"""Bind a ledger to task inputs while retaining durable child runs."""

from render import TaskContext

from . import types as t


class LedgerTasks:
    def __init__(self, ctx: TaskContext, ledger: str | t.CostLedger) -> None:
        self.ctx = ctx
        self.ledger_id = ledger if isinstance(ledger, str) else ledger["ledgerId"]

    async def classify(self, input: t.ClassifyInput) -> t.ClassifyResult:
        from .classify import classify

        return await self.ctx.run(classify, {**input, "ledger": self.ledger_id})

    async def summarize(self, input: t.SummarizeInput) -> t.SummarizeResult:
        from .summarize import summarize

        return await self.ctx.run(summarize, {**input, "ledger": self.ledger_id})

    async def complete(self, input: t.CompleteInput) -> t.CompleteResult:
        from .complete import complete

        return await self.ctx.run(complete, {**input, "ledger": self.ledger_id})

    async def extract(self, input: t.ExtractInput) -> t.ExtractResult:
        from .extract import extract

        return await self.ctx.run(extract, {**input, "ledger": self.ledger_id})

    async def extract_strict(self, input: t.ExtractStrictInput) -> t.ExtractStrictResult:
        from .extract_strict import extract_strict

        return await self.ctx.run(extract_strict, {**input, "ledger": self.ledger_id})

    async def chat_turn(self, input: t.ChatTurnInput) -> t.ChatTurnResult:
        from .chat_turn import chat_turn

        return await self.ctx.run(chat_turn, {**input, "ledger": self.ledger_id})

    async def moderate(self, input: t.ModerateInput) -> t.ModerateResult:
        from .moderate import moderate

        return await self.ctx.run(moderate, {**input, "ledger": self.ledger_id})

    async def translate(self, input: t.TranslateInput) -> t.TranslateResult:
        from .translate import translate

        return await self.ctx.run(translate, {**input, "ledger": self.ledger_id})

    async def rerank(self, input: t.RerankInput) -> t.RerankResult:
        from .rerank import rerank

        return await self.ctx.run(rerank, {**input, "ledger": self.ledger_id})

    async def embed(self, input: t.EmbedInput) -> t.EmbedResult:
        from .embed import embed

        return await self.ctx.run(embed, {**input, "ledger": self.ledger_id})

    async def cost_report(self, *, close: bool = False) -> t.CostReportResult:
        from .cost_report import cost_report

        return await self.ctx.run(cost_report, {"ledger": self.ledger_id, "close": close})


def with_ledger(ctx: TaskContext, ledger: str | t.CostLedger) -> LedgerTasks:
    return LedgerTasks(ctx, ledger)
