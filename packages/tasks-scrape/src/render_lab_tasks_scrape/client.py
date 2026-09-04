"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
import re
from collections import deque
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Protocol, cast

import httpx
from render_lab_tasks_core.http import ApiError

from . import types as t
from .html import decode, host, links, markdown, metadata, title, visible_text


class Port(Protocol):
    async def crawl(self, input: t.CrawlInput) -> t.CrawlResult: ...
    async def extract(self, input: t.ExtractInput) -> t.ExtractResult: ...
    async def extract_links(self, input: t.FetchInput) -> t.LinksResult: ...
    async def extract_metadata(self, input: t.FetchInput) -> t.MetadataResult: ...
    async def sitemap(self, input: t.FetchInput) -> t.SitemapResult: ...
    async def to_markdown(self, input: t.FetchInput) -> t.ToMarkdownResult: ...
    async def fetch(self, input: t.FetchInput) -> t.FetchResult: ...


@dataclass(frozen=True)
class Deps:
    scrape: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http

    async def fetch(self, input: t.FetchInput) -> t.FetchResult:
        response = await self.http.get(
            input["url"], headers=input.get("headers", {}), follow_redirects=True
        )
        if response.status_code == 429 or response.status_code >= 500:
            raise ApiError(
                response.status_code, f"scrape.fetch {input['url']} failed: {response.status_code}"
            )
        return {
            "url": str(response.url),
            "status": response.status_code,
            "ok": response.is_success,
            "contentType": response.headers.get("content-type", ""),
            "body": response.text,
        }

    async def extract(self, input: t.ExtractInput) -> t.ExtractResult:
        return {
            "title": title(input["html"]),
            "text": visible_text(input["html"]),
            "links": links(input["html"], input.get("baseUrl")),
        }

    async def extract_links(self, input: t.FetchInput) -> t.LinksResult:
        page = await self.fetch(input)
        return {"url": page["url"], "links": links(page["body"], page["url"])}

    async def extract_metadata(self, input: t.FetchInput) -> t.MetadataResult:
        page = await self.fetch(input)
        return cast(t.MetadataResult, {"url": page["url"], **metadata(page["body"])})

    async def to_markdown(self, input: t.FetchInput) -> t.ToMarkdownResult:
        page = await self.fetch(input)
        return {
            "url": page["url"],
            "title": title(page["body"]),
            "markdown": markdown(page["body"], page["url"]),
        }

    async def sitemap(self, input: t.FetchInput) -> t.SitemapResult:
        page = await self.fetch(input)
        urls = [
            decode(m.strip())
            for m in re.findall(r"<loc>\s*([\s\S]*?)\s*</loc>", page["body"], re.I)
        ]
        return {"url": page["url"], "urls": [url for url in urls if url]}

    async def crawl(self, input: t.CrawlInput) -> t.CrawlResult:
        queue = deque([input["startUrl"]])
        visited: set[str] = set()
        pages: list[t.CrawlResultPagesItem] = []
        while queue and len(pages) < input.get("maxPages", 10):
            url = queue.popleft()
            if url in visited:
                continue
            visited.add(url)
            page = await self.fetch({"url": url, "headers": input.get("headers", {})})
            if not page["ok"]:
                continue
            pages.append({"url": page["url"], "title": title(page["body"])})
            for link in links(page["body"], page["url"]):
                if link in visited:
                    continue
                if input.get("sameHost", True) and host(link) != host(input["startUrl"]):
                    continue
                queue.append(link)
        return {"pages": pages}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(scrape=Client(http))


ScrapePort = Port
ScrapeClient = Client
ScrapeDeps = Deps
