from typing import Literal, NotRequired, TypedDict


class LlmUsage(TypedDict, total=False):
    inputTokens: int
    outputTokens: int
    estimatedCostUsd: float


class LabelOption(TypedDict):
    name: str
    description: NotRequired[str]


class ClassifyInput(TypedDict):
    text: str
    labels: list[LabelOption]
    maxLabels: NotRequired[int | None]
    model: NotRequired[str | None]
    ledger: NotRequired[str | None]


class ClassifyResult(TypedDict):
    labels: list[str]
    reasoning: NotRequired[str]
    model: str
    usage: NotRequired[LlmUsage]


class SummarizeInput(TypedDict):
    text: str
    instructions: NotRequired[str | None]
    maxWords: NotRequired[int | None]
    model: NotRequired[str | None]
    ledger: NotRequired[str | None]


class SummarizeResult(TypedDict):
    summary: str
    model: str
    usage: NotRequired[LlmUsage]


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(TypedDict):
    model: str
    messages: list[ChatMessage]
    system: NotRequired[str]
    maxTokens: NotRequired[int]


class ChatResult(TypedDict):
    text: str
    model: str
    provider: Literal["openai", "anthropic", "google"]
    usage: NotRequired[LlmUsage]
