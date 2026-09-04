from typing import Any, Literal, NotRequired, TypedDict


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
    stopReason: NotRequired[Literal["end", "length", "refusal"]]
    text: str
    model: str
    provider: Literal["openai", "anthropic", "google"]
    usage: NotRequired[LlmUsage]


class CostReportResultTotals(TypedDict):
    calls: float
    inputTokens: float
    outputTokens: float
    estimatedCostUsd: NotRequired[float]


class ChatTurnInputMessagesItem(TypedDict):
    role: Literal["user"] | Literal["assistant"]
    content: str


class CompleteInput(TypedDict):
    prompt: str
    system: NotRequired[str]
    skills: NotRequired[list[str]]
    maxTokens: NotRequired[int]
    model: NotRequired[str]
    ledger: NotRequired[str]


class CompleteResult(TypedDict):
    text: str
    model: str
    stopReason: NotRequired[Literal["end"] | Literal["length"] | Literal["refusal"]]
    usage: NotRequired[LlmUsage]


class EmbedInput(TypedDict):
    texts: list[str]
    model: NotRequired[str]
    ledger: NotRequired[str]


class EmbedResult(TypedDict):
    embeddings: list[list[float]]
    model: str
    usage: NotRequired[LlmUsage]


class ExtractInput(TypedDict):
    text: str
    schema: dict[str, Any]
    instructions: NotRequired[str]
    maxTokens: NotRequired[int]
    model: NotRequired[str]
    ledger: NotRequired[str]


class ExtractResult(TypedDict):
    data: Any
    model: str
    usage: NotRequired[LlmUsage]


class ChatTurnInput(TypedDict):
    messages: list[ChatTurnInputMessagesItem]
    system: NotRequired[str]
    skills: NotRequired[list[str]]
    maxTokens: NotRequired[int]
    model: NotRequired[str]
    ledger: NotRequired[str]


class LoadSkillInput(TypedDict):
    source: str
    maxChars: NotRequired[float]


class Skill(TypedDict):
    name: str
    description: str
    text: str
    source: str


class ChatTurnResult(TypedDict):
    text: str
    model: str
    stopReason: NotRequired[Literal["end"] | Literal["length"] | Literal["refusal"]]
    usage: NotRequired[LlmUsage]


class RerankInput(TypedDict):
    query: str
    documents: list[str]
    topN: NotRequired[float]
    model: NotRequired[str]
    ledger: NotRequired[str]


class RankedDocument(TypedDict):
    index: float
    score: float


class RerankResult(TypedDict):
    ranked: list[RankedDocument]
    model: str
    usage: NotRequired[LlmUsage]


class ModerateInput(TypedDict):
    text: str
    categories: NotRequired[list[str]]
    model: NotRequired[str]
    ledger: NotRequired[str]


class ModerateResult(TypedDict):
    flagged: bool
    categories: list[str]
    reasoning: NotRequired[str]
    model: str
    usage: NotRequired[LlmUsage]


class TranslateInput(TypedDict):
    text: str
    targetLang: str
    sourceLang: NotRequired[str]
    model: NotRequired[str]
    ledger: NotRequired[str]


class TranslateResult(TypedDict):
    text: str
    targetLang: str
    model: str
    usage: NotRequired[LlmUsage]


class CostLedger(TypedDict):
    ledgerId: str


class CostReportInput(TypedDict):
    ledger: str
    close: NotRequired[bool]


class CostReportLine(TypedDict):
    task: str
    model: str
    calls: float
    inputTokens: float
    outputTokens: float
    estimatedCostUsd: NotRequired[float]


class CostReportResult(TypedDict):
    lines: list[CostReportLine]
    totals: CostReportResultTotals


class ExtractStrictInput(TypedDict):
    text: str
    schema: dict[str, Any]
    instructions: NotRequired[str]
    maxTokens: NotRequired[int]
    model: NotRequired[str]
    ledger: NotRequired[str]
    toolName: NotRequired[str]


class ExtractStrictResult(TypedDict):
    data: Any
    model: str
    usage: NotRequired[LlmUsage]


type StopReason = Literal["end", "length", "refusal"]


class StructuredRequest(ChatRequest):
    schema: dict[str, Any]
    toolName: NotRequired[str]
    toolDescription: NotRequired[str]


class StructuredResult(TypedDict):
    data: dict[str, Any]
    model: str
    provider: Literal["openai", "anthropic", "google"]
    usage: NotRequired[LlmUsage]


class EmbedRequest(TypedDict):
    model: str
    texts: list[str]
