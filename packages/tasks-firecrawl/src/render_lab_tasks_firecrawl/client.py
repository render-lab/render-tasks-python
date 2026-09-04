"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal, Protocol, cast
from urllib.parse import urlsplit

import httpx
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    loads_json,
    nullish,
    required,
)

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def without(value: Mapping[str, Any], *keys: str) -> dict[str, Any]:
    return {k: v for k, v in value.items() if k not in keys}


def kind_path(kind: t.FirecrawlJobKind) -> str:
    return "crawl" if kind == "crawl" else "batch/scrape"


def document(value: Any) -> t.FirecrawlDocument:
    row = obj(value)
    meta = obj(row.get("metadata"))
    doc: dict[str, Any] = {
        "url": nullish(
            meta.get("sourceURL"), nullish(meta.get("url"), nullish(row.get("url"), ""))
        ),
        "title": nullish(meta.get("title"), ""),
        "description": nullish(meta.get("description"), ""),
        "statusCode": meta["statusCode"] if numeric(meta.get("statusCode")) else None,
    }
    for key in ("markdown", "html", "rawHtml", "summary"):
        if isinstance(row.get(key), str):
            doc[key] = row[key]
    for key in ("links", "images"):
        if isinstance(row.get(key), list):
            doc[key] = row[key]
    return cast(t.FirecrawlDocument, doc)


def chars(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def content_budget(doc: t.FirecrawlDocument, maximum: float) -> None:
    n = sum(
        chars(cast(str, doc.get(k, "")))
        for k in ("title", "description", "markdown", "html", "rawHtml", "summary")
    )
    n += sum(chars(v) for k in ("links", "images") for v in cast(list[str], doc.get(k, [])))
    if n > maximum:
        raise ValueError(
            f"Firecrawl document {doc['url'] or '(unknown url)'} is "
            f"{n} characters, exceeding maxContentChars "
            f"{js_string(maximum)}. Reduce maxResults or "
            f"maxContentChars."
        )


def job(kind: t.FirecrawlJobKind, id: str, value: Any) -> t.FirecrawlJobState:
    row = obj(value)
    return {
        "jobId": id,
        "kind": kind,
        "status": nullish(row.get("status"), "scraping"),
        "completed": nullish(row.get("completed"), 0),
        "total": nullish(row.get("total"), 0),
        "creditsUsed": nullish(row.get("creditsUsed"), 0),
        "expiresAt": nullish(row.get("expiresAt"), ""),
    }


class Port(Protocol):
    async def await_batch_scrape(self, input: t.AwaitJobInput) -> t.FirecrawlJobState: ...
    async def await_crawl(self, input: t.AwaitJobInput) -> t.FirecrawlJobState: ...
    async def await_extract(self, input: t.AwaitExtractInput) -> t.ExtractResult: ...
    async def cancel_batch_scrape(self, input: t.CancelJobInput) -> t.CancelJobResult: ...
    async def cancel_crawl(self, input: t.CancelJobInput) -> t.CancelJobResult: ...
    async def get_job_results(self, input: t.GetJobResultsInput) -> t.JobResultsPage: ...
    async def map(self, input: t.MapInput) -> t.MapResult: ...
    async def scrape(self, input: t.ScrapeInput) -> t.ScrapeResult: ...
    async def search(self, input: t.SearchInput) -> t.SearchResult: ...
    async def start_batch_scrape(self, input: t.StartBatchScrapeInput) -> t.FirecrawlJobRef: ...
    async def start_crawl(self, input: t.StartCrawlInput) -> t.FirecrawlJobRef: ...
    async def start_extract(self, input: t.StartExtractInput) -> t.ExtractJobRef: ...


@dataclass(frozen=True)
class Deps:
    firecrawl: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env

        def auth() -> dict[str, str]:
            return {"authorization": "Bearer " + required(self.env, "FIRECRAWL_API_KEY")}

        self.api = HttpClient(
            http, "https://api.firecrawl.dev/v2", auth=auth, label="Firecrawl API"
        )
        self.absolute = HttpClient(http, "", auth=auth, label="Firecrawl API")

    async def scrape(self, input: t.ScrapeInput) -> t.ScrapeResult:
        data = obj(
            await self.api.call("/scrape", method="POST", body=without(input, "maxContentChars"))
        )
        doc = document(nullish(data.get("data"), data))
        content_budget(doc, input["maxContentChars"])
        result: t.ScrapeResult = {"document": doc}
        warning = nullish(data.get("warning"), obj(data.get("data")).get("warning"))
        if warning:
            result["warning"] = warning
        return result

    async def map(self, input: t.MapInput) -> t.MapResult:
        data = obj(await self.api.call("/map", method="POST", body=input))
        return {
            "links": [
                {"url": r, "title": "", "description": ""}
                if isinstance(r, str)
                else {
                    "url": nullish(obj(r).get("url"), ""),
                    "title": nullish(obj(r).get("title"), ""),
                    "description": nullish(obj(r).get("description"), ""),
                }
                for r in array(data.get("links"))
            ]
        }

    async def search(self, input: t.SearchInput) -> t.SearchResult:
        data = obj(
            await self.api.call("/search", method="POST", body=without(input, "maxContentChars"))
        )
        groups = (
            [("web", data["data"])]
            if isinstance(data.get("data"), list)
            else [
                ("web", obj(data.get("data")).get("web", [])),
                ("news", obj(data.get("data")).get("news", [])),
            ]
        )
        hits: list[t.SearchHit] = []
        for source, rows in groups:
            for i, value in enumerate(rows):
                row = obj(value)
                hit: t.SearchHit = {
                    "source": cast(Literal["web", "news"], source),
                    "url": nullish(row.get("url"), ""),
                    "title": nullish(row.get("title"), ""),
                    "description": nullish(row.get("description"), ""),
                    "position": row["position"] if numeric(row.get("position")) else i + 1,
                }
                if any(
                    row.get(k) or isinstance(row.get(k), dict)
                    for k in ("markdown", "html", "rawHtml", "summary", "metadata")
                ):
                    doc = document(row)
                    content_budget(doc, input["maxContentChars"])
                    hit["document"] = doc
                hits.append(hit)
        result: t.SearchResult = {"hits": hits}
        if data.get("warning"):
            result["warning"] = data["warning"]
        return result

    async def start_crawl(self, input: t.StartCrawlInput) -> t.FirecrawlJobRef:
        data = obj(await self.api.call("/crawl", method="POST", body=input))
        return {
            "jobId": nullish(data.get("id"), ""),
            "kind": "crawl",
            "statusUrl": nullish(data.get("url"), ""),
        }

    async def start_batch_scrape(self, input: t.StartBatchScrapeInput) -> t.FirecrawlJobRef:
        data = obj(await self.api.call("/batch/scrape", method="POST", body=input))
        return {
            "jobId": nullish(data.get("id"), ""),
            "kind": "batch",
            "statusUrl": nullish(data.get("url"), ""),
        }

    async def _await(self, kind: t.FirecrawlJobKind, id: str) -> t.FirecrawlJobState:
        result = job(kind, id, await self.api.call("/" + kind_path(kind) + "/" + enc(id)))
        label = "crawl" if kind == "crawl" else "batch scrape"
        status = result["status"]
        if status == "completed":
            return result
        if status == "scraping":
            raise RuntimeError(f"Firecrawl {label} {id} is still scraping.")
        if status in ("failed", "cancelled"):
            raise RuntimeError(f"Firecrawl {label} {id} ended with status {status}.")
        raise RuntimeError(f"Unknown Firecrawl {label} status: {status}")

    async def await_crawl(self, input: t.AwaitJobInput) -> t.FirecrawlJobState:
        return await self._await("crawl", input["jobId"])

    async def await_batch_scrape(self, input: t.AwaitJobInput) -> t.FirecrawlJobState:
        return await self._await("batch", input["jobId"])

    async def _cancel(self, kind: t.FirecrawlJobKind, id: str) -> t.CancelJobResult:
        try:
            await self.api.call(
                "/" + kind_path(kind) + "/" + enc(id), method="DELETE", response_type="text"
            )
        except ApiError as error:
            if error.status != 404:
                raise
        return {"jobId": id, "kind": kind, "status": "cancelled"}

    async def cancel_crawl(self, input: t.CancelJobInput) -> t.CancelJobResult:
        return await self._cancel("crawl", input["jobId"])

    async def cancel_batch_scrape(self, input: t.CancelJobInput) -> t.CancelJobResult:
        return await self._cancel("batch", input["jobId"])

    async def get_job_results(self, input: t.GetJobResultsInput) -> t.JobResultsPage:
        if input.get("cursor"):
            cursor = input["cursor"]
            url = urlsplit(cursor)
            if (
                url.scheme != "https"
                or url.hostname != "api.firecrawl.dev"
                or url.port not in (None, 443)
                or url.username is not None
                or url.password is not None
            ):
                raise ValueError(
                    "Firecrawl cursor must use https://api.firecrawl.dev to "
                    "receive API credentials."
                )
            raw = obj(loads_json(await self.absolute.call(cursor, response_type="text")))
        else:
            raw = obj(
                await self.api.call("/" + kind_path(input["kind"]) + "/" + enc(input["jobId"]))
            )
        docs = [document(v) for v in array(raw.get("data"))[: int(input["maxResults"])]]
        for doc in docs:
            content_budget(doc, input["maxContentChars"])
        return {
            "job": job(input["kind"], input["jobId"], raw),
            "documents": docs,
            "nextCursor": raw.get("next"),
        }

    async def start_extract(self, input: t.StartExtractInput) -> t.ExtractJobRef:
        if not input.get("urls") and not input.get("prompt"):
            raise ValueError("firecrawl.startExtract requires at least one URL or a prompt.")
        raw = obj(await self.api.call("/extract", method="POST", body=input))
        return {
            "jobId": nullish(raw.get("id"), ""),
            "statusUrl": nullish(raw.get("url"), ""),
            "invalidURLs": array(raw.get("invalidURLs")),
        }

    async def await_extract(self, input: t.AwaitExtractInput) -> t.ExtractResult:
        id = input["jobId"]
        raw = obj(await self.api.call("/extract/" + enc(id)))
        status = nullish(raw.get("status"), "processing")
        if status == "processing":
            raise RuntimeError(f"Firecrawl extract {id} is still processing.")
        if status in ("failed", "cancelled"):
            raise RuntimeError(
                f"Firecrawl extract {id} ended with status {status}: "
                f"{nullish(raw.get('error'), '')}"
            )
        size = len(
            json.dumps(
                raw.get("data"), ensure_ascii=False, separators=(",", ":"), allow_nan=False
            ).encode()
        )
        if size > input["maxOutputBytes"]:
            raise ValueError(
                f"Firecrawl extraction result is {size} bytes, exceeding "
                f"maxOutputBytes {js_string(input['maxOutputBytes'])}. "
                f"Reduce the extraction schema or maxOutputBytes."
            )
        result: t.ExtractResult = {
            "jobId": id,
            "status": "completed",
            "data": raw.get("data"),
            "expiresAt": nullish(raw.get("expiresAt"), ""),
        }
        if isinstance(raw.get("sources"), list):
            result["sources"] = raw["sources"]
        return result


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(firecrawl=Client(http))


FirecrawlPort = Port
FirecrawlClient = Client
FirecrawlDeps = Deps
