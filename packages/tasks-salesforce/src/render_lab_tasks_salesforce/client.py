"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.bounded import assert_byte_limit, validate_byte_limit
from render_lab_tasks_core.http import ApiError, enc, loads_json, nullish, pick, query, required

from . import types as t

API = "/services/data/v67.0"


def job_path(input: Mapping[str, Any]) -> str:
    if input["kind"] not in ("ingest", "query"):
        raise ValueError("kind must be ingest or query")
    return API + "/jobs/" + str(input["kind"]) + "/" + enc(input["jobId"])


def record(row: Any, fallback: str) -> t.SalesforceRecord:
    return {
        "id": nullish(row.get("Id"), nullish(row.get("id"), "")),
        "object": (row.get("attributes") or {}).get("type", fallback),
        "fields": {k: v for k, v in row.items() if k not in ("Id", "attributes")},
    }


class Port(Protocol):
    async def await_bulk_job(self, input: t.AwaitBulkJobInput) -> t.BulkJob: ...
    async def cancel_bulk_job(self, input: t.CancelBulkJobInput) -> t.CancelBulkJobResult: ...
    async def create_record(self, input: t.CreateRecordInput) -> t.RecordMutationResult: ...
    async def delete_record(self, input: t.DeleteRecordInput) -> t.DeleteRecordResult: ...
    async def get_bulk_job(self, input: t.GetBulkJobInput) -> t.BulkJob: ...
    async def get_bulk_results(self, input: t.GetBulkResultsInput) -> t.BulkResults: ...
    async def get_record(self, input: t.GetRecordInput) -> t.SalesforceRecord: ...
    async def query_records(self, input: t.QueryRecordsInput) -> t.QueryRecordsResult: ...
    async def submit_bulk_ingest(self, input: t.SubmitBulkIngestInput) -> t.BulkJobRef: ...
    async def submit_bulk_query(self, input: t.SubmitBulkQueryInput) -> t.BulkJobRef: ...
    async def update_record(self, input: t.UpdateRecordInput) -> t.UpdateRecordResult: ...
    async def upsert_record(self, input: t.UpsertRecordInput) -> t.RecordMutationResult: ...


@dataclass(frozen=True)
class Deps:
    salesforce: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http

    async def _call(
        self,
        path: str,
        method: str = "GET",
        body: Any = None,
        *,
        raw: bool = False,
        allow404: bool = False,
    ) -> httpx.Response:
        headers = {"authorization": "Bearer " + required(self.env, "SALESFORCE_ACCESS_TOKEN")}
        content = None
        if body is not None:
            headers["content-type"] = "text/csv" if raw else "application/json"
            content = (
                body
                if raw
                else json.dumps(body, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            )
        response = await self.http.request(
            method,
            required(self.env, "SALESFORCE_INSTANCE_URL").rstrip("/") + path,
            headers=headers,
            content=content,
        )
        if not response.is_success and not (allow404 and response.status_code == 404):
            raise ApiError(
                response.status_code,
                f"Salesforce {path} failed: {response.status_code} {response.text}",
            )
        return response

    async def get_record(self, input: t.GetRecordInput) -> t.SalesforceRecord:
        path = API + "/sobjects/" + enc(input["object"]) + "/" + enc(input["recordId"])
        if input.get("fields"):
            path += "?fields=" + ",".join(input["fields"])
        row = loads_json((await self._call(path)).content)
        return record(row, input["object"])

    async def query_records(self, input: t.QueryRecordsInput) -> t.QueryRecordsResult:
        if (input.get("soql") is not None) == (input.get("nextRecordsUrl") is not None):
            raise ValueError(
                "salesforce.queryRecords requires exactly one of soql or nextRecordsUrl."
            )
        path = input.get("nextRecordsUrl")
        if path is None:
            path = API + "/query?q=" + enc(input["soql"])
        row = loads_json((await self._call(path)).content)
        rows = row.get("records", [])
        return {
            "records": [record(r, "") for r in rows],
            "totalSize": row.get("totalSize", len(rows)),
            "done": row.get("done") is not False,
            "nextRecordsUrl": row.get("nextRecordsUrl"),
        }

    async def create_record(self, input: t.CreateRecordInput) -> t.RecordMutationResult:
        row = loads_json(
            (
                await self._call(API + "/sobjects/" + enc(input["object"]), "POST", input["fields"])
            ).content
        )
        return {"id": row["id"], "object": input["object"], "created": True}

    async def update_record(self, input: t.UpdateRecordInput) -> t.UpdateRecordResult:
        await self._call(
            API + "/sobjects/" + enc(input["object"]) + "/" + enc(input["recordId"]),
            "PATCH",
            input["fields"],
        )
        return {"id": input["recordId"], "object": input["object"], "updated": True}

    async def upsert_record(self, input: t.UpsertRecordInput) -> t.RecordMutationResult:
        response = await self._call(
            API
            + "/sobjects/"
            + enc(input["object"])
            + "/"
            + enc(input["externalIdField"])
            + "/"
            + enc(input["externalId"]),
            "PATCH",
            input["fields"],
        )
        row: dict[str, Any] = {}
        if response.status_code != 204:
            try:
                row = loads_json((response).content)
            except ValueError:
                pass
        id = row.get("id") or response.headers.get("location", "").split("/")[-1]
        return {"id": id, "object": input["object"], "created": response.status_code == 201}

    async def delete_record(self, input: t.DeleteRecordInput) -> t.DeleteRecordResult:
        await self._call(
            API + "/sobjects/" + enc(input["object"]) + "/" + enc(input["recordId"]),
            "DELETE",
            allow404=True,
        )
        return {"id": input["recordId"], "object": input["object"], "deleted": True}

    async def submit_bulk_ingest(self, input: t.SubmitBulkIngestInput) -> t.BulkJobRef:
        if input["operation"] == "upsert" and not input.get("externalIdFieldName"):
            raise ValueError(
                "salesforce.submitBulkIngest requires externalIdFieldName when operation "
                "is 'upsert'."
            )
        assert_byte_limit("salesforce.submitBulkIngest csv", input["csv"].encode(), 4_000_000)
        body = {
            **pick(
                input, "object", "operation", "externalIdFieldName", "lineEnding", "columnDelimiter"
            ),
            "contentType": "CSV",
        }
        row = loads_json((await self._call(API + "/jobs/ingest", "POST", body)).content)
        id = row["id"]
        try:
            await self._call(
                API + "/jobs/ingest/" + enc(id) + "/batches", "PUT", input["csv"], raw=True
            )
            closed = loads_json(
                (
                    await self._call(
                        API + "/jobs/ingest/" + enc(id), "PATCH", {"state": "UploadComplete"}
                    )
                ).content
            )
        except Exception as error:
            raise RuntimeError(
                f"Salesforce bulk ingest job {id} was created but upload/close failed. "
                f"Inspect or abort that job before resubmitting: {error}"
            ) from error
        return {"id": id, "kind": "ingest", "state": closed.get("state", "UploadComplete")}

    async def submit_bulk_query(self, input: t.SubmitBulkQueryInput) -> t.BulkJobRef:
        body = {
            "operation": input.get("operation", "query"),
            "query": input["soql"],
            "contentType": "CSV",
            **pick(input, "columnDelimiter", "lineEnding"),
        }
        row = loads_json((await self._call(API + "/jobs/query", "POST", body)).content)
        return {"id": row["id"], "kind": "query", "state": row.get("state", "UploadComplete")}

    async def get_bulk_job(self, input: t.GetBulkJobInput) -> t.BulkJob:
        row = loads_json((await self._call(job_path(input))).content)
        return {
            "id": row.get("id", ""),
            "kind": input["kind"],
            "state": row.get("state", "Open"),
            "object": row.get("object"),
            "operation": row.get("operation", ""),
            "createdAt": row.get("createdDate"),
            "processedRecords": row.get("numberRecordsProcessed", 0),
            "failedRecords": row.get("numberRecordsFailed", 0),
            "errorMessage": row.get("errorMessage"),
        }

    async def await_bulk_job(self, input: t.AwaitBulkJobInput) -> t.BulkJob:
        job = await self.get_bulk_job(input)
        if job["state"] == "JobComplete":
            return job
        if job["state"] in ("Open", "UploadComplete", "InProgress"):
            raise RuntimeError(
                f"Salesforce bulk job {input['jobId']} is {job['state']}; still processing."
            )
        if job["state"] in ("Aborted", "Failed"):
            suffix = ": " + job["errorMessage"] if job["errorMessage"] else "."
            raise RuntimeError(
                f"Salesforce bulk job {input['jobId']} ended terminally with state {job['state']}"
                + suffix
            )
        raise RuntimeError(f"Unknown Salesforce bulk job state: {job['state']}")

    async def get_bulk_results(self, input: t.GetBulkResultsInput) -> t.BulkResults:
        path = job_path(input)
        if input["kind"] == "query":
            params: dict[str, Any] = {"maxRecords": input.get("maxRecords", 10000)}
            if input.get("locator"):
                params["locator"] = input["locator"]
            path += "/results?" + query(params)
        else:
            suffix = {
                "successful": "successfulResults",
                "failed": "failedResults",
                "unprocessed": "unprocessedrecords",
            }.get(input["resultType"])
            if suffix is None:
                raise ValueError("query results require a query job")
            path += "/" + suffix
        limit = validate_byte_limit(input.get("maxBytes", 3500000), 4_000_000)
        response = await self._call(path)
        csv = response.text
        assert_byte_limit("salesforce.getBulkResults csv", csv.encode(), limit)
        locator = response.headers.get("sforce-locator")
        count = response.headers.get("sforce-numberofrecords")
        return {
            "jobId": input["jobId"],
            "resultType": input["resultType"],
            "csv": csv,
            "nextLocator": locator if locator and locator != "null" else None,
            "recordCount": float(count) if count else None,
            "byteCount": len(csv.encode()),
        }

    async def cancel_bulk_job(self, input: t.CancelBulkJobInput) -> t.CancelBulkJobResult:
        response = await self._call(job_path(input), "PATCH", {"state": "Aborted"}, allow404=True)
        row: dict[str, Any] = {}
        if response.status_code != 404:
            try:
                row = loads_json((response).content)
            except ValueError:
                pass
        return {
            "id": row.get("id", input["jobId"]),
            "kind": input["kind"],
            "state": row.get("state", "Aborted"),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(salesforce=Client(http))


SalesforcePort = Port
SalesforceClient = Client
SalesforceDeps = Deps
