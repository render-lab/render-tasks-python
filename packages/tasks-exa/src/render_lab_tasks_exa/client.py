"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    query,
    required,
)

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def without(value: Mapping[str, Any], *keys: str) -> dict[str, Any]:
    return {k: v for k, v in value.items() if k not in keys}


def cost(row: Mapping[str, Any]) -> Any:
    value = obj(row.get("costDollars")).get("total")
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def document(row: Mapping[str, Any]) -> t.ExaDocument:
    return cast(
        t.ExaDocument,
        {
            "id": row["id"],
            "url": row["url"],
            "title": nullish(row.get("title"), ""),
            "publishedDate": row.get("publishedDate"),
            "author": row.get("author"),
            **pick(row, "text", "highlights", "summary"),
        },
    )


def content_budget(docs: Sequence[t.ExaDocument], maximum: float, op: str, hint: str) -> None:
    strings = [
        v for d in docs for v in [d.get("text", ""), d.get("summary", ""), *d.get("highlights", [])]
    ]
    n = sum(len(v.encode("utf-16-le")) // 2 for v in strings)
    if n > maximum:
        raise ValueError(
            f"{op} returned {n} content characters, over the "
            f"maxContentChars limit of {js_string(maximum)}. {hint}"
        )


def output_budget(value: Any, maximum: float, op: str, hint: str) -> None:
    n = len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())
    if n > maximum:
        raise ValueError(
            f"{op} returned {n} bytes, over the maxOutputBytes limit "
            f"of {js_string(maximum)}. {hint}"
        )


def agent_status(value: Any) -> t.AgentStatus:
    return (
        cast(t.AgentStatus, value)
        if value in ("queued", "running", "completed", "failed", "cancelled")
        else "queued"
    )


def webset(value: Any) -> t.WebsetDTO:
    row = obj(value)
    status = row.get("status")
    return {
        "id": row["id"],
        "externalId": nullish(row.get("externalId"), ""),
        "status": status if status in ("idle", "pending", "running", "paused") else "pending",
        "title": row.get("title"),
        "dashboardUrl": row.get("dashboardUrl"),
        "createdAt": row["createdAt"],
        "updatedAt": row["updatedAt"],
    }


def item(row: Mapping[str, Any]) -> t.WebsetItem:
    props = obj(row.get("properties"))
    values = row.get("enrichments")
    enriched = (
        {
            obj(v)["id"] if isinstance(obj(v).get("id"), str) else str(i): v
            for i, v in enumerate(values)
        }
        if isinstance(values, list)
        else obj(values)
    )
    title = next(
        (
            v
            for v in (
                obj(props.get("company")).get("name"),
                obj(props.get("article")).get("title"),
                obj(props.get("custom")).get("title"),
                props.get("title"),
            )
            if v is not None
        ),
        "",
    )
    return {
        "id": row["id"],
        "websetId": row["websetId"],
        "url": props["url"] if isinstance(props.get("url"), str) else "",
        "title": title,
        "entity": props,
        "enrichments": enriched,
        "createdAt": row["createdAt"],
        "updatedAt": row["updatedAt"],
    }


class Port(Protocol):
    async def answer(self, input: t.AnswerInput) -> t.AnswerResult: ...
    async def await_agent(self, input: t.AwaitAgentInput) -> t.AgentResult: ...
    async def await_webset(self, input: t.AwaitWebsetInput) -> t.WebsetDTO: ...
    async def cancel_agent(self, input: t.CancelAgentInput) -> t.CancelAgentResult: ...
    async def cancel_webset(self, input: t.CancelWebsetInput) -> t.CancelWebsetResult: ...
    async def create_webset(self, input: t.CreateWebsetInput) -> t.WebsetDTO: ...
    async def create_webset_monitor(
        self, input: t.CreateWebsetMonitorInput
    ) -> t.WebsetMonitorDTO: ...
    async def delete_webset(self, input: t.DeleteWebsetInput) -> t.DeleteWebsetResult: ...
    async def get_contents(self, input: t.GetContentsInput) -> t.ContentsResult: ...
    async def list_webset_items(self, input: t.ListWebsetItemsInput) -> t.WebsetItemsPage: ...
    async def search(self, input: t.SearchInput) -> t.SearchResult: ...
    async def start_agent(self, input: t.StartAgentInput) -> t.AgentRunRef: ...


@dataclass(frozen=True)
class Deps:
    exa: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            "https://api.exa.ai",
            auth=lambda: {"x-api-key": required(self.env, "EXA_API_KEY")},
            label="Exa API",
        )

    async def search(self, input: t.SearchInput) -> t.SearchResult:
        body = without(input, "maxContentChars")
        body.setdefault("contents", {"text": {"maxCharacters": 10000}})
        row = obj(await self.api.call("/search", method="POST", body=body))
        docs = [document(v) for v in array(row.get("results"))]
        content_budget(
            docs, input["maxContentChars"], "exa.search", "Reduce numResults or maxContentChars."
        )
        return {
            "requestId": row["requestId"],
            "searchType": nullish(row.get("resolvedSearchType"), input.get("type", "auto")),
            "results": docs,
            "costDollars": cost(row),
        }

    async def get_contents(self, input: t.GetContentsInput) -> t.ContentsResult:
        if not input["urls"]:
            raise ValueError("Must provide at least one URL")
        row = obj(
            await self.api.call("/contents", method="POST", body=without(input, "maxContentChars"))
        )
        docs = [document(v) for v in array(row.get("results"))]
        content_budget(
            docs,
            input["maxContentChars"],
            "exa.getContents",
            "Request fewer URLs or reduce maxContentChars.",
        )
        statuses: list[t.ContentsResultStatusesItem] = []
        for value in array(row.get("statuses")):
            status: t.ContentsResultStatusesItem = {
                "id": value["id"],
                "status": "error" if value.get("status") == "error" else "success",
            }
            if value.get("error") is not None:
                error = obj(value["error"])
                status["error"] = {
                    "tag": nullish(error.get("tag"), ""),
                    "httpStatusCode": error.get("httpStatusCode"),
                }
            statuses.append(status)
        return {
            "requestId": row["requestId"],
            "results": docs,
            "statuses": statuses,
            "costDollars": cost(row),
        }

    async def answer(self, input: t.AnswerInput) -> t.AnswerResult:
        row = obj(
            await self.api.call(
                "/answer",
                method="POST",
                body={
                    "query": input["query"],
                    "text": input.get("includeCitationText", False),
                    "stream": False,
                    "model": "exa",
                },
            )
        )
        docs = [document(v) for v in array(row.get("citations"))]
        content_budget(
            docs,
            input["maxContentChars"],
            "exa.answer",
            "Set includeCitationText to false or reduce maxContentChars.",
        )
        return {
            "requestId": nullish(row.get("requestId"), ""),
            "answer": row.get("answer"),
            "citations": docs,
            "costDollars": cost(row),
        }

    async def start_agent(self, input: t.StartAgentInput) -> t.AgentRunRef:
        row = obj(await self.api.call("/agent/runs", method="POST", body=input))
        return {"runId": row["id"], "status": agent_status(row.get("status"))}

    async def await_agent(self, input: t.AwaitAgentInput) -> t.AgentResult:
        row = obj(await self.api.call("/agent/runs/" + enc(input["runId"])))
        status = agent_status(row.get("status"))
        if status in ("queued", "running"):
            raise RuntimeError(f"Exa agent {input['runId']} is still {status}.")
        if status in ("failed", "cancelled"):
            error = obj(row.get("error")).get("message")
            raise RuntimeError(
                error
                if isinstance(error, str) and error
                else f"Exa agent run {row['id']} ended with status {row.get('status')}."
            )
        output = obj(row.get("output"))
        grounding: list[t.AgentGrounding] = [
            {
                "field": g["field"],
                "citations": [
                    {"url": c["url"], "title": nullish(c.get("title"), "")} for c in g["citations"]
                ],
                "confidence": g.get("confidence")
                if g.get("confidence") in ("low", "medium", "high")
                else None,
            }
            for g in array(output.get("grounding"))
        ]
        result: t.AgentResult = {
            "runId": row["id"],
            "status": "completed",
            "text": output.get("text"),
            "structured": output.get("structured"),
            "grounding": grounding,
            "costDollars": cost(row),
        }
        output_budget(
            result,
            input["maxOutputBytes"],
            "exa.awaitAgent",
            "Narrow the agent output schema or raise maxOutputBytes.",
        )
        return result

    async def _terminal(self, path: str, method: str) -> None:
        try:
            await self.api.call(path, method=method, response_type="text")
        except ApiError as error:
            if error.status not in (404, 409):
                raise

    async def cancel_agent(self, input: t.CancelAgentInput) -> t.CancelAgentResult:
        await self._terminal("/agent/runs/" + enc(input["runId"]) + "/cancel", "POST")
        return {"runId": input["runId"], "status": "cancelled"}

    async def create_webset(self, input: t.CreateWebsetInput) -> t.WebsetDTO:
        if not input["externalId"].strip():
            raise ValueError(
                "exa.createWebset requires a non-blank externalId to recover duplicate creates."
            )
        body = {
            "externalId": input["externalId"],
            "search": pick(input, "query", "count", "criteria", "entity"),
            **pick(input, "enrichments", "metadata"),
        }
        try:
            row = await self.api.call("/websets/v0/websets", method="POST", body=body)
        except ApiError as error:
            if error.status != 409:
                raise
            row = await self.api.call("/websets/v0/websets/" + enc(input["externalId"]))
        return webset(row)

    async def await_webset(self, input: t.AwaitWebsetInput) -> t.WebsetDTO:
        result = webset(await self.api.call("/websets/v0/websets/" + enc(input["websetId"])))
        if result["status"] == "idle":
            return result
        raise RuntimeError(f"Exa Webset {input['websetId']} is {result['status']}.")

    async def cancel_webset(self, input: t.CancelWebsetInput) -> t.CancelWebsetResult:
        await self._terminal("/websets/v0/websets/" + enc(input["websetId"]) + "/cancel", "POST")
        return {"websetId": input["websetId"], "status": "idle"}

    async def delete_webset(self, input: t.DeleteWebsetInput) -> t.DeleteWebsetResult:
        await self._terminal("/websets/v0/websets/" + enc(input["websetId"]), "DELETE")
        return {"websetId": input["websetId"], "deleted": True}

    async def list_webset_items(self, input: t.ListWebsetItemsInput) -> t.WebsetItemsPage:
        params: dict[str, Any] = {}
        if input.get("cursor"):
            params["cursor"] = input["cursor"]
        if input["limit"]:
            params["limit"] = input["limit"]
        row = obj(
            await self.api.call(
                "/websets/v0/websets/"
                + enc(input["websetId"])
                + "/items"
                + ("?" + query(params) if params else "")
            )
        )
        result: t.WebsetItemsPage = {
            "items": [item(v) for v in row["data"]],
            "nextCursor": row.get("nextCursor"),
            "hasMore": row["hasMore"],
        }
        output_budget(
            result,
            input["maxOutputBytes"],
            "exa.listWebsetItems",
            "Reduce limit or raise maxOutputBytes.",
        )
        return result

    async def create_webset_monitor(self, input: t.CreateWebsetMonitorInput) -> t.WebsetMonitorDTO:
        if len(input["cron"].split()) != 5:
            raise ValueError("exa.createWebsetMonitor requires a five-field Unix cron expression.")
        row = obj(
            await self.api.call(
                "/websets/v0/monitors",
                method="POST",
                body={
                    "websetId": input["websetId"],
                    "cadence": {
                        "cron": input["cron"],
                        "timezone": input.get("timezone", "Etc/UTC"),
                    },
                    "behavior": {
                        "type": "search",
                        "config": {
                            "behavior": input.get("behavior", "append"),
                            "count": input["count"],
                            "query": input["query"],
                        },
                    },
                },
            )
        )
        return {
            "id": row["id"],
            "websetId": row["websetId"],
            "status": "disabled" if row.get("status") == "disabled" else "enabled",
            "cron": row["cadence"]["cron"],
            "timezone": row["cadence"]["timezone"],
            "nextRunAt": row.get("nextRunAt"),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(exa=Client(http))


ExaPort = Port
ExaClient = Client
ExaDeps = Deps
