"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import ApiError, HttpClient, enc, nullish, pick, query, required

from . import types as t


class Port(Protocol):
    async def delete_dns_record(self, input: t.DeleteDnsRecordInput) -> t.DeleteDnsRecordResult: ...
    async def deploy_worker(self, input: t.DeployWorkerInput) -> t.DeployWorkerResult: ...
    async def dns_upsert(self, input: t.DnsUpsertInput) -> t.DnsUpsertResult: ...
    async def list_dns_records(self, input: t.ListDnsRecordsInput) -> list[t.DnsRecord]: ...
    async def purge_cache(self, input: t.PurgeCacheInput) -> t.PurgeCacheResult: ...
    async def workers_kv_get(self, input: t.WorkersKvGetInput) -> t.WorkersKvGetResult: ...
    async def workers_kv_put(self, input: t.WorkersKvPutInput) -> t.WorkersKvPutResult: ...


@dataclass(frozen=True)
class Deps:
    cloudflare: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            "https://api.cloudflare.com/client/v4",
            auth=lambda: {"authorization": "Bearer " + required(self.env, "CLOUDFLARE_API_TOKEN")},
            label="Cloudflare API",
        )

    def _id(self, input: Mapping[str, Any], field: str, env: str) -> str:
        value = nullish(input.get(field), self.env.get(env))
        if not value:
            raise ValueError(f"A {field} is required: pass {{ {field} }} or set {env}.")
        return str(value)

    def _zone(self, input: Mapping[str, Any]) -> str:
        return self._id(input, "zoneId", "CLOUDFLARE_ZONE_ID")

    def _kv(self, input: Mapping[str, Any]) -> str:
        account = self._id(input, "accountId", "CLOUDFLARE_ACCOUNT_ID")
        namespace = self._id(input, "namespaceId", "CLOUDFLARE_KV_NAMESPACE_ID")
        return f"/accounts/{account}/storage/kv/namespaces/{namespace}/values/{enc(input['key'])}"

    async def _call(self, path: str, **kwargs: Any) -> Any:
        data = await self.http.call(path, **kwargs)
        if isinstance(data, dict) and data.get("success") is False:
            detail = "; ".join(
                nullish(e.get("message"), "") for e in data.get("errors", []) if isinstance(e, dict)
            )
            raise RuntimeError(f"Cloudflare API {path} failed: {detail}".strip())
        return data

    async def purge_cache(self, input: t.PurgeCacheInput) -> Any:
        zone = self._zone(input)
        body = (
            {"files": input["files"]}
            if input.get("files")
            else {"purge_everything": nullish(input.get("everything"), True)}
        )
        await self._call(f"/zones/{zone}/purge_cache", method="POST", body=body)
        return {"zoneId": zone, "purged": True}

    async def dns_upsert(self, input: t.DnsUpsertInput) -> Any:
        path = f"/zones/{self._zone(input)}/dns_records"
        existing = await self._call(path + "?" + query(pick(input, "type", "name")))
        rows = (existing or {}).get("result")
        found = rows[0] if isinstance(rows, list) and rows else None
        body = {
            **pick(input, "type", "name", "content"),
            "ttl": nullish(input.get("ttl"), 1),
            "proxied": nullish(input.get("proxied"), False),
        }
        data = await self._call(
            path + (f"/{found['id']}" if found is not None else ""),
            method="PUT" if found is not None else "POST",
            body=body,
        )
        result = (data or {}).get("result") or {}
        return {
            "recordId": nullish(result.get("id"), ""),
            "name": nullish(result.get("name"), input["name"]),
        }

    async def deploy_worker(self, input: t.DeployWorkerInput) -> Any:
        account = self._id(input, "accountId", "CLOUDFLARE_ACCOUNT_ID")
        path = f"/accounts/{account}/workers/scripts/{enc(input['scriptName'])}"
        # Use HTTPX's multipart encoder; only the script content comes from the caller.
        upload = httpx.Request(
            "PUT",
            "https://api.cloudflare.com/client/v4" + path,
            files={
                "metadata": (
                    None,
                    json.dumps({"main_module": "worker.js"}),
                    "application/json",
                ),
                "worker.js": ("worker.js", input["script"], "application/javascript+module"),
            },
        )
        await self._call(
            path,
            method="PUT",
            raw_body=upload.read().decode("utf-8"),
            headers={"content-type": upload.headers["content-type"]},
        )
        return {"scriptName": input["scriptName"], "deployed": True}

    async def list_dns_records(self, input: t.ListDnsRecordsInput) -> Any:
        params = query({k: input[k] for k in ("type", "name") if input.get(k)})
        data = await self._call(
            f"/zones/{self._zone(input)}/dns_records" + ("?" + params if params else "")
        )
        rows = (data or {}).get("result")
        return (
            [
                {
                    **{k: nullish(r.get(k), "") for k in ("id", "type", "name", "content")},
                    "proxied": nullish(r.get("proxied"), False),
                }
                for r in rows
            ]
            if isinstance(rows, list)
            else []
        )

    async def delete_dns_record(self, input: t.DeleteDnsRecordInput) -> Any:
        data = await self._call(
            f"/zones/{self._zone(input)}/dns_records/{input['recordId']}", method="DELETE"
        )
        return {
            "id": nullish(((data or {}).get("result") or {}).get("id"), input["recordId"]),
            "deleted": True,
        }

    async def workers_kv_put(self, input: t.WorkersKvPutInput) -> Any:
        await self._call(
            self._kv(input),
            method="PUT",
            raw_body=input["value"],
            headers={"content-type": "text/plain"},
        )
        return {"key": input["key"], "stored": True}

    async def workers_kv_get(self, input: t.WorkersKvGetInput) -> Any:
        try:
            value = await self.http.call(self._kv(input), response_type="text")
        except ApiError as error:
            if error.status != 404:
                raise
            value = None
        return {"key": input["key"], "value": value}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(cloudflare=Client(http))


CloudflarePort = Port
CloudflareClient = Client
CloudflareDeps = Deps
