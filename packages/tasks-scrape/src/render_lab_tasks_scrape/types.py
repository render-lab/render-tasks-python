"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import NotRequired, TypedDict


class CrawlResultPagesItem(TypedDict):
    url: str
    title: str


class FetchInput(TypedDict):
    url: str
    headers: NotRequired[dict[str, str]]


class FetchResult(TypedDict):
    url: str
    status: float
    ok: bool
    contentType: str
    body: str


class ExtractInput(TypedDict):
    html: str
    baseUrl: NotRequired[str]


class ExtractResult(TypedDict):
    title: str
    text: str
    links: list[str]


class PageMetadata(TypedDict):
    title: str
    description: str
    ogTitle: NotRequired[str]
    ogImage: NotRequired[str]
    canonical: NotRequired[str]


class ToMarkdownResult(TypedDict):
    url: str
    title: str
    markdown: str


class LinksResult(TypedDict):
    url: str
    links: list[str]


class MetadataResult(PageMetadata):
    url: str


class SitemapResult(TypedDict):
    url: str
    urls: list[str]


class CrawlInput(TypedDict):
    startUrl: str
    maxPages: NotRequired[float]
    sameHost: NotRequired[bool]
    headers: NotRequired[dict[str, str]]


class CrawlResult(TypedDict):
    pages: list[CrawlResultPagesItem]
