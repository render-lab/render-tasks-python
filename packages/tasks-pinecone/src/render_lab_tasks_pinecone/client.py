"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol, cast
from urllib.parse import urlencode, urlsplit

import httpx
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    query,
)

from . import types as t


def number(value: Any) -> float | None:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def iso(value: str | None) -> str | None:
    return (
        None
        if value is None
        else datetime.fromisoformat(value.replace("Z", "+00:00"))
        .astimezone(UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def enforce(value: Any, operation: str) -> None:
    size = len(
        json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    )
    if size >= 4194304:
        raise ValueError(
            f"{operation} returned {size} bytes, at or above the 4 MB task-result limit. "
            "Lower the limit (fewer IDs, a smaller topK, or a tighter page) and retry."
        )


def index_dto(raw: Any) -> dict[str, Any]:
    spec = (raw.get("spec") or {}).get("serverless") or {}
    status = raw["status"]["state"]
    status = {"ScalingUpPodSize": "ScalingUp", "ScalingDownPodSize": "ScalingDown"}.get(
        status, status
    )
    if status not in ("Ready", "Initializing", "ScalingUp", "ScalingDown", "Terminating"):
        status = "Unknown"
    return {
        "name": raw["name"],
        "host": raw["host"],
        "dimension": raw.get("dimension", 0),
        "metric": raw["metric"] if raw["metric"] in ("dotproduct", "euclidean") else "cosine",
        "cloud": spec.get("cloud") if spec.get("cloud") in ("aws", "gcp", "azure") else None,
        "region": spec.get("region"),
        "status": status,
        "ready": raw["status"]["ready"],
    }


def namespace_dto(raw: Any) -> t.NamespaceDTO:
    return {
        "name": raw.get("name", ""),
        "recordCount": number(raw.get("record_count")),
        "schema": raw.get("schema"),
    }


class Port(Protocol):
    async def await_import(self, input: t.AwaitImportInput) -> t.ImportDTO: ...
    async def cancel_import(self, input: t.CancelImportInput) -> t.CancelImportResult: ...
    async def create_namespace(self, input: t.CreateNamespaceInput) -> t.NamespaceDTO: ...
    async def delete_index(self, input: t.DeleteIndexInput) -> t.DeleteIndexResult: ...
    async def delete_namespace(self, input: t.DeleteNamespaceInput) -> t.DeleteNamespaceResult: ...
    async def delete_vectors(self, input: t.DeleteVectorsInput) -> t.DeleteVectorsResult: ...
    async def fetch_vectors(self, input: t.FetchVectorsInput) -> t.FetchVectorsResult: ...
    async def list_namespaces(self, input: t.ListNamespacesInput) -> t.ListNamespacesResult: ...
    async def provision_index(self, input: t.ProvisionIndexInput) -> t.IndexDTO: ...
    async def search(self, input: t.SearchInput) -> t.SearchResult: ...
    async def start_import(self, input: t.StartImportInput) -> t.ImportDTO: ...
    async def upsert_vectors(self, input: t.UpsertVectorsInput) -> t.UpsertVectorsResult: ...


@dataclass(frozen=True)
class Deps:
    pinecone: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.api = HttpClient(
            http, "https://api.pinecone.io", auth=self._auth, label="Pinecone API"
        )

    def _auth(self) -> dict[str, str]:
        key = self.env.get("PINECONE_API_KEY")
        if not key:
            raise ValueError(
                
                    "PINECONE_API_KEY is not set. Pinecone tasks read it lazily on "
                    "first use; set it in the environment."
                
            )
        return {"Api-Key": key, "X-Pinecone-API-Version": "2026-04"}

    async def _index(self, name: str) -> Any:
        return await self.api.call(f"/indexes/{enc(name)}")

    async def _data(self, name: str) -> HttpClient:
        model = await self._index(name)
        host = model["host"]
        base = host if "://" in host else "https://" + host
        parsed = urlsplit(base)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError(
                "Pinecone index host must be an HTTPS host without embedded credentials"
            )
        return HttpClient(self.http, base.rstrip("/"), auth=self._auth, label="Pinecone data API")

    async def provision_index(self, input: t.ProvisionIndexInput) -> t.IndexDTO:
        try:
            dto = index_dto(await self._index(input["name"]))
            mismatches = [
                f"{k} {js_string(dto[k])} != {js_string(input[k])}"
                for k in ("dimension", "metric", "cloud", "region")
                if dto[k] != input[k]
            ]
            if mismatches:
                raise ValueError(
                    
                        f'Pinecone index "{input["name"]}" exists with incompatible '
                        f"immutable settings: {', '.join(mismatches)}"
                    
                )
        except ApiError as error:
            if error.status != 404:
                raise
            await self.api.call(
                "/indexes",
                method="POST",
                body={
                    **pick(input, "name", "dimension", "metric", "tags"),
                    "spec": {"serverless": {"cloud": input["cloud"], "region": input["region"]}},
                    "deletion_protection": input.get("deletionProtection", "disabled"),
                },
            )
            dto = index_dto(await self._index(input["name"]))
        if dto["status"] == "Terminating":
            raise ValueError(f'Pinecone index "{input["name"]}" entered terminal status undefined')
        if dto["status"] != "Ready":
            raise ValueError(f'Pinecone index "{input["name"]}" is still provisioning')
        return cast(t.IndexDTO, dto)

    async def _convergent(
        self, api: HttpClient, path: str, *, method: str = "DELETE", body: Any = None
    ) -> None:
        try:
            if body is None:
                await api.call(path, method=method)
            else:
                await api.call(path, method=method, body=body)
        except ApiError as error:
            if error.status not in (404, 409):
                raise

    async def delete_index(self, input: t.DeleteIndexInput) -> t.DeleteIndexResult:
        await self._convergent(self.api, f"/indexes/{enc(input['name'])}")
        return {"name": input["name"], "deleted": True}

    async def create_namespace(self, input: t.CreateNamespaceInput) -> t.NamespaceDTO:
        if not input["name"].strip():
            raise ValueError("pinecone.createNamespace requires a nonempty namespace name.")
        api = await self._data(input["indexName"])
        try:
            result = await api.call(
                "/namespaces", method="POST", body=pick(input, "name", "schema")
            )
        except ApiError as error:
            if error.status != 409:
                raise
            result = await api.call(f"/namespaces/{enc(input['name'])}")
        return namespace_dto(result)

    async def list_namespaces(self, input: t.ListNamespacesInput) -> t.ListNamespacesResult:
        if input.get("limit", 0) > 1000:
            raise ValueError(
                
                    f"pinecone.listNamespaces limit {input['limit']} exceeds the "
                    f"1,000-item maximum. Lower the limit and page with paginationToken."
                
            )
        api = await self._data(input["indexName"])
        params = pick(input, "limit", "prefix")
        if input.get("paginationToken"):
            params["paginationToken"] = input["paginationToken"]
        raw = await api.call("/namespaces" + ("?" + query(params) if params else ""))
        result: t.ListNamespacesResult = {
            "namespaces": [namespace_dto(n) for n in raw.get("namespaces", [])],
            "nextPaginationToken": (raw.get("pagination") or {}).get("next"),
            "totalCount": number(raw.get("total_count")),
        }
        enforce(result, "pinecone.listNamespaces")
        return result

    async def delete_namespace(self, input: t.DeleteNamespaceInput) -> t.DeleteNamespaceResult:
        api = await self._data(input["indexName"])
        await self._convergent(api, f"/namespaces/{enc(input['name'])}")
        return {"indexName": input["indexName"], "name": input["name"], "deleted": True}

    async def upsert_vectors(self, input: t.UpsertVectorsInput) -> t.UpsertVectorsResult:
        vectors = input["vectors"]
        if not vectors:
            raise ValueError("pinecone.upsertVectors requires at least one vector.")
        if len(vectors) > 1000:
            raise ValueError(
                
                    f"pinecone.upsertVectors accepts at most 1,000 vectors per call; "
                    f"got {len(vectors)}. Split the batch."
                
            )
        seen = set()
        dimension = len(vectors[0]["values"])
        for vector in vectors:
            identifier = vector["id"]
            if not identifier.strip():
                raise ValueError("pinecone.upsertVectors requires a nonempty id on every vector.")
            if identifier in seen:
                raise ValueError(
                    f'pinecone.upsertVectors received duplicate vector id "{identifier}".'
                )
            seen.add(identifier)
            if not vector["values"]:
                raise ValueError(f'pinecone.upsertVectors vector "{identifier}" has empty values.')
            if len(vector["values"]) != dimension:
                raise ValueError(
                    
                        f'pinecone.upsertVectors vector "{identifier}" has dimension '
                        f"{len(vector['values'])}, expected {dimension}."
                    
                )
            sparse = vector.get("sparseValues")
            if sparse is not None and len(sparse["indices"]) != len(sparse["values"]):
                raise ValueError(
                    
                        f'pinecone.upsertVectors vector "{identifier}" sparse indices/values '
                        f"length mismatch."
                    
                )
        api = await self._data(input["indexName"])
        await api.call(
            "/vectors/upsert",
            method="POST",
            body={"vectors": vectors, "namespace": input.get("namespace") or "__default__"},
        )
        return {"upsertedCount": len(vectors)}

    async def fetch_vectors(self, input: t.FetchVectorsInput) -> t.FetchVectorsResult:
        if not input["ids"]:
            raise ValueError("pinecone.fetchVectors requires at least one id.")
        if len(input["ids"]) > 1000:
            raise ValueError(
                
                    f"pinecone.fetchVectors accepts at most 1,000 ids per call; got "
                    f"{len(input['ids'])}. Split the batch."
                
            )
        api = await self._data(input["indexName"])
        params = [("ids", identifier) for identifier in input["ids"]] + [
            ("namespace", input.get("namespace") or "__default__")
        ]
        raw = await api.call("/vectors/fetch?" + urlencode(params))
        vectors: dict[str, t.VectorDTO] = {}
        for key, record in raw.get("vectors", {}).items():
            item: t.VectorDTO = {"id": record["id"], "values": record.get("values") or []}
            if "sparseValues" in record:
                item["sparseValues"] = record["sparseValues"]
            if "metadata" in record:
                item["metadata"] = (
                    record["metadata"] if isinstance(record["metadata"], dict) else {}
                )
            vectors[key] = item
        result: t.FetchVectorsResult = {
            "namespace": nullish(raw.get("namespace"), input.get("namespace", "")),
            "vectors": vectors,
        }
        enforce(result, "pinecone.fetchVectors")
        return result

    async def delete_vectors(self, input: t.DeleteVectorsInput) -> t.DeleteVectorsResult:
        modes = [k for k in ("ids", "deleteAll", "filter") if k in input]
        if len(modes) != 1:
            raise ValueError(
                
                    f"pinecone.deleteVectors requires exactly one of ids, deleteAll, "
                    f"or filter; got {', '.join(modes) if modes else 'none'}."
                
            )
        api = await self._data(input["indexName"])
        body = {
            **pick(input, "ids", "filter"),
            "namespace": input.get("namespace") or "__default__",
        }
        if "deleteAll" in input:
            body["deleteAll"] = True
        await self._convergent(api, "/vectors/delete", method="POST", body=body)
        return {"deleted": True}

    async def search(self, input: t.SearchInput) -> t.SearchResult:
        if ("vector" in input) == ("id" in input):
            raise ValueError(
                "pinecone.search requires exactly one of vector or id as the query selector."
            )
        if input["topK"] < 1 or input["topK"] > 1000:
            raise ValueError(f"pinecone.search topK {input['topK']} must be between 1 and 1,000.")
        api = await self._data(input["indexName"])
        raw = await api.call(
            "/query",
            method="POST",
            body={
                **pick(input, "vector", "id", "topK", "filter", "includeValues", "includeMetadata"),
                "namespace": input.get("namespace") or "__default__",
            },
        )
        matches: list[t.SearchMatchDTO] = []
        for row in raw.get("matches", []):
            match: t.SearchMatchDTO = {
                "id": row["id"],
                "score": nullish(number(row.get("score")), 0),
            }
            if "values" in row:
                match["values"] = row["values"]
            if "metadata" in row:
                match["metadata"] = row["metadata"] if isinstance(row["metadata"], dict) else {}
            matches.append(match)
        result: t.SearchResult = {
            "namespace": nullish(raw.get("namespace"), input.get("namespace") or "__default__"),
            "matches": matches,
        }
        enforce(result, "pinecone.search")
        return result

    async def start_import(self, input: t.StartImportInput) -> t.ImportDTO:
        api = await self._data(input["indexName"])
        if not input["uri"]:
            raise ValueError(
                
                    "`uri` field is required and must start with the scheme of a "
                    "supported storage provider."
                
            )
        body: dict[str, Any] = {
            "uri": input["uri"],
            "errorMode": {"onError": input.get("errorMode") or "continue"},
        }
        if input.get("integration"):
            body["integrationId"] = input["integration"]
        result = await api.call("/bulk/imports", method="POST", body=body)
        return {
            "id": result.get("id", ""),
            "uri": input["uri"],
            "status": "Pending",
            "createdAt": None,
            "finishedAt": None,
            "percentComplete": None,
            "error": None,
        }

    async def await_import(self, input: t.AwaitImportInput) -> t.ImportDTO:
        api = await self._data(input["indexName"])
        raw = await api.call(f"/bulk/imports/{enc(input['importId'])}")
        status = raw.get("status")
        if status not in ("Pending", "InProgress", "Completed", "Failed", "Cancelled"):
            status = "Unknown"
        result: t.ImportDTO = {
            "id": raw.get("id", input["importId"]),
            "uri": raw.get("uri", ""),
            "status": status,
            "createdAt": iso(raw.get("createdAt")),
            "finishedAt": iso(raw.get("finishedAt")),
            "percentComplete": number(raw.get("percentComplete")),
            "error": raw.get("error"),
        }
        if status == "Completed":
            return result
        if status in ("Pending", "InProgress", "Unknown"):
            raise ValueError(
                f"Pinecone import {input['importId']} is still in progress ({status})."
            )
        suffix = f": {result['error']}" if status == "Failed" and result["error"] else ""
        raise ValueError(
            f"Pinecone import {input['importId']} entered terminal status {status}{suffix}."
        )

    async def cancel_import(self, input: t.CancelImportInput) -> t.CancelImportResult:
        api = await self._data(input["indexName"])
        await self._convergent(api, f"/bulk/imports/{enc(input['importId'])}")
        return {"indexName": input["indexName"], "importId": input["importId"], "cancelled": True}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(pinecone=Client(http))


PineconePort = Port
PineconeClient = Client
PineconeDeps = Deps
