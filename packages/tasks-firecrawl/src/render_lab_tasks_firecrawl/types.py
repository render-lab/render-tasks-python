"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class ExtractResultSourcesItem(TypedDict):
    url: str
    title: str


type JsonPrimitive = str | float | bool | None

type JsonValue = JsonPrimitive | list[JsonValue] | dict[str, JsonValue]

type FirecrawlFormat = (
    Literal["markdown"]
    | Literal["html"]
    | Literal["rawHtml"]
    | Literal["links"]
    | Literal["images"]
    | Literal["summary"]
)

type FirecrawlJobKind = Literal["crawl"] | Literal["batch"]

type FirecrawlJobStatus = (
    Literal["scraping"] | Literal["completed"] | Literal["failed"] | Literal["cancelled"]
)


class FirecrawlDocument(TypedDict):
    url: str
    title: str
    description: str
    statusCode: float | None
    markdown: NotRequired[str]
    html: NotRequired[str]
    rawHtml: NotRequired[str]
    links: NotRequired[list[str]]
    images: NotRequired[list[str]]
    summary: NotRequired[str]


class ScrapeOptions(TypedDict):
    formats: NotRequired[list[FirecrawlFormat]]
    onlyMainContent: NotRequired[bool]
    includeTags: NotRequired[list[str]]
    excludeTags: NotRequired[list[str]]
    maxAge: NotRequired[float]


class WebhookConfig(TypedDict):
    url: str
    events: NotRequired[
        list[
            Literal["started"]
            | Literal["page"]
            | Literal["completed"]
            | Literal["failed"]
            | Literal["cancelled"]
        ]
    ]
    metadata: NotRequired[dict[str, str]]


class ScrapeInput(ScrapeOptions):
    url: str
    maxContentChars: float


class ScrapeResult(TypedDict):
    document: FirecrawlDocument
    warning: NotRequired[str]


class MapInput(TypedDict):
    url: str
    search: NotRequired[str]
    limit: float
    sitemap: NotRequired[Literal["include"] | Literal["skip"] | Literal["only"]]
    includeSubdomains: NotRequired[bool]


class MapLink(TypedDict):
    url: str
    title: str
    description: str


class MapResult(TypedDict):
    links: list[MapLink]


class SearchInput(TypedDict):
    query: str
    limit: float
    sources: NotRequired[list[Literal["web"] | Literal["news"]]]
    scrapeOptions: NotRequired[ScrapeOptions]
    maxContentChars: float


class SearchHit(TypedDict):
    source: Literal["web"] | Literal["news"]
    url: str
    title: str
    description: str
    position: float | None
    document: NotRequired[FirecrawlDocument]


class SearchResult(TypedDict):
    hits: list[SearchHit]
    warning: NotRequired[str]


class FirecrawlJobRef(TypedDict):
    jobId: str
    kind: FirecrawlJobKind
    statusUrl: str


class StartCrawlInput(TypedDict):
    url: str
    limit: float
    maxDepth: NotRequired[float]
    includePaths: NotRequired[list[str]]
    excludePaths: NotRequired[list[str]]
    allowExternalLinks: NotRequired[bool]
    scrapeOptions: NotRequired[ScrapeOptions]
    webhook: NotRequired[WebhookConfig]


class StartBatchScrapeInput(TypedDict):
    urls: list[str]
    maxConcurrency: NotRequired[float]
    ignoreInvalidURLs: NotRequired[bool]
    options: NotRequired[ScrapeOptions]
    webhook: NotRequired[WebhookConfig]


class AwaitJobInput(TypedDict):
    jobId: str


class FirecrawlJobState(TypedDict):
    jobId: str
    kind: FirecrawlJobKind
    status: FirecrawlJobStatus
    completed: float
    total: float
    creditsUsed: float
    expiresAt: str


class CancelJobInput(TypedDict):
    jobId: str


class CancelJobResult(TypedDict):
    jobId: str
    kind: FirecrawlJobKind
    status: Literal["cancelled"]


class GetJobResultsInput(TypedDict):
    jobId: str
    kind: FirecrawlJobKind
    cursor: NotRequired[str]
    maxResults: float
    maxContentChars: float


class JobResultsPage(TypedDict):
    job: FirecrawlJobState
    documents: list[FirecrawlDocument]
    nextCursor: str | None


class StartExtractInput(TypedDict):
    urls: NotRequired[list[str]]
    prompt: NotRequired[str]
    schema: NotRequired[dict[str, JsonValue]]
    enableWebSearch: NotRequired[bool]
    ignoreInvalidURLs: NotRequired[bool]
    webhook: NotRequired[WebhookConfig]


class ExtractJobRef(TypedDict):
    jobId: str
    statusUrl: str
    invalidURLs: list[str]


class AwaitExtractInput(TypedDict):
    jobId: str
    maxOutputBytes: float


class ExtractResult(TypedDict):
    jobId: str
    status: Literal["completed"]
    data: JsonValue
    expiresAt: str
    sources: NotRequired[list[ExtractResultSourcesItem]]
