"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class ContentsResultStatusesItemError(TypedDict):
    tag: str
    httpStatusCode: float | None


class CreateWebsetInputEntity(TypedDict):
    type: str


class AgentGroundingCitationsItem(TypedDict):
    url: str
    title: str


class ContentsResultStatusesItem(TypedDict):
    id: str
    status: Literal["success"] | Literal["error"]
    error: NotRequired[ContentsResultStatusesItemError]


class ExaContentsOptionsSummaryVariant2(TypedDict):
    query: NotRequired[str]


class ExaContentsOptionsHighlightsVariant2(TypedDict):
    query: NotRequired[str]
    numSentences: NotRequired[float]


class ExaContentsOptionsTextVariant2(TypedDict):
    maxCharacters: float


type JsonPrimitive = str | float | bool | None

type JsonValue = JsonPrimitive | list[JsonValue] | dict[str, JsonValue]

type JsonObject = dict[str, JsonValue]

type ExaSearchType = (
    Literal["auto"]
    | Literal["fast"]
    | Literal["deep-lite"]
    | Literal["deep"]
    | Literal["deep-reasoning"]
    | Literal["instant"]
)


class ExaDocument(TypedDict):
    id: str
    url: str
    title: str
    publishedDate: str | None
    author: str | None
    text: NotRequired[str]
    highlights: NotRequired[list[str]]
    summary: NotRequired[str]


class ExaContentsOptions(TypedDict):
    text: NotRequired[bool | ExaContentsOptionsTextVariant2]
    highlights: NotRequired[bool | ExaContentsOptionsHighlightsVariant2]
    summary: NotRequired[bool | ExaContentsOptionsSummaryVariant2]


class SearchInput(TypedDict):
    query: str
    type: NotRequired[ExaSearchType]
    numResults: float
    includeDomains: NotRequired[list[str]]
    excludeDomains: NotRequired[list[str]]
    startPublishedDate: NotRequired[str]
    endPublishedDate: NotRequired[str]
    contents: NotRequired[ExaContentsOptions]
    maxContentChars: float


class SearchResult(TypedDict):
    requestId: str
    searchType: str
    results: list[ExaDocument]
    costDollars: float | None


class GetContentsInput(ExaContentsOptions):
    urls: list[str]
    maxContentChars: float


class ContentsResult(TypedDict):
    requestId: str
    results: list[ExaDocument]
    statuses: list[ContentsResultStatusesItem]
    costDollars: float | None


class AnswerInput(TypedDict):
    query: str
    includeCitationText: NotRequired[bool]
    maxContentChars: float


class AnswerResult(TypedDict):
    requestId: str
    answer: JsonValue
    citations: list[ExaDocument]
    costDollars: float | None


type AgentEffort = (
    Literal["minimal"]
    | Literal["low"]
    | Literal["medium"]
    | Literal["high"]
    | Literal["xhigh"]
    | Literal["auto"]
)

type AgentStatus = (
    Literal["queued"]
    | Literal["running"]
    | Literal["completed"]
    | Literal["failed"]
    | Literal["cancelled"]
)


class StartAgentInput(TypedDict):
    query: str
    outputSchema: NotRequired[JsonObject]
    effort: NotRequired[AgentEffort]
    previousRunId: NotRequired[str]


class AgentRunRef(TypedDict):
    runId: str
    status: AgentStatus


class AgentPendingState(TypedDict):
    runId: str
    status: Literal["queued"] | Literal["running"]


class AwaitAgentInput(TypedDict):
    runId: str
    maxOutputBytes: float


class AgentGrounding(TypedDict):
    field: str
    citations: list[AgentGroundingCitationsItem]
    confidence: Literal["low"] | Literal["medium"] | Literal["high"] | None


class AgentResult(TypedDict):
    runId: str
    status: Literal["completed"]
    text: str | None
    structured: JsonValue | None
    grounding: list[AgentGrounding]
    costDollars: float | None


class CancelAgentInput(TypedDict):
    runId: str


class CancelAgentResult(TypedDict):
    runId: str
    status: Literal["cancelled"]


class WebsetCriterion(TypedDict):
    description: str


class WebsetEnrichment(TypedDict):
    description: str
    format: Literal["text"] | Literal["number"] | Literal["date"] | Literal["boolean"]


class CreateWebsetInput(TypedDict):
    externalId: str
    query: str
    count: float
    criteria: NotRequired[list[WebsetCriterion]]
    entity: NotRequired[CreateWebsetInputEntity]
    enrichments: NotRequired[list[WebsetEnrichment]]
    metadata: NotRequired[dict[str, str]]


type WebsetStatus = Literal["idle"] | Literal["pending"] | Literal["running"] | Literal["paused"]


class WebsetDTO(TypedDict):
    id: str
    externalId: str
    status: WebsetStatus
    title: str | None
    dashboardUrl: str | None
    createdAt: str
    updatedAt: str


class AwaitWebsetInput(TypedDict):
    websetId: str


class CancelWebsetInput(TypedDict):
    websetId: str


class CancelWebsetResult(TypedDict):
    websetId: str
    status: Literal["idle"]


class WebsetItem(TypedDict):
    id: str
    websetId: str
    url: str
    title: str
    entity: JsonObject
    enrichments: JsonObject
    createdAt: str
    updatedAt: str


class ListWebsetItemsInput(TypedDict):
    websetId: str
    cursor: NotRequired[str]
    limit: float
    maxOutputBytes: float


class WebsetItemsPage(TypedDict):
    items: list[WebsetItem]
    nextCursor: str | None
    hasMore: bool


class CreateWebsetMonitorInput(TypedDict):
    websetId: str
    cron: str
    timezone: NotRequired[str]
    query: str
    count: float
    behavior: NotRequired[Literal["append"] | Literal["override"]]


class WebsetMonitorDTO(TypedDict):
    id: str
    websetId: str
    status: Literal["enabled"] | Literal["disabled"]
    cron: str
    timezone: str
    nextRunAt: str | None


class DeleteWebsetInput(TypedDict):
    websetId: str


class DeleteWebsetResult(TypedDict):
    websetId: str
    deleted: Literal[True]
