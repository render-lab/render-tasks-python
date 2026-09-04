"""Explicit registration and public task exports."""

from ._app import app
from .classify import classify, classify_impl
from .summarize import summarize, summarize_impl

__all__ = ["app", "classify", "classify_impl", "summarize", "summarize_impl"]

from .chat_turn import chat_turn, chat_turn_impl
from .complete import complete, complete_impl
from .cost_report import cost_report, cost_report_impl
from .embed import embed, embed_impl
from .extract import extract, extract_impl
from .extract_strict import extract_strict, extract_strict_impl
from .load_skill import load_skill, load_skill_impl
from .moderate import moderate, moderate_impl
from .open_cost_ledger import open_cost_ledger, open_cost_ledger_impl
from .rerank import rerank, rerank_impl
from .translate import translate, translate_impl

__all__ += [
    "chat_turn",
    "chat_turn_impl",
    "complete",
    "complete_impl",
    "extract",
    "extract_impl",
    "extract_strict",
    "extract_strict_impl",
    "translate",
    "translate_impl",
    "moderate",
    "moderate_impl",
    "rerank",
    "rerank_impl",
    "embed",
    "embed_impl",
    "load_skill",
    "load_skill_impl",
    "open_cost_ledger",
    "open_cost_ledger_impl",
    "cost_report",
    "cost_report_impl",
]
