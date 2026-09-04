"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, enc, nullish, pick, query, required

from . import types as t


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def number_string(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return "null" if value is None else str(value)


def association(id: str | None, type_id: int) -> list[dict[str, Any]]:
    return (
        [
            {
                "to": {"id": id},
                "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": type_id}],
            }
        ]
        if id
        else []
    )


def to_crm(raw: Any) -> dict[str, Any]:
    result = {"id": str(raw["id"]), "properties": nullish(raw.get("properties"), {})}
    for key in ("createdAt", "updatedAt"):
        if isinstance(raw.get(key), str):
            result[key] = raw[key]
    return result


class Port(Protocol):
    async def add_to_list(self, input: t.AddToListInput) -> t.AddToListResult: ...
    async def create_company(self, input: t.CreateCompanyInput) -> t.CreateCompanyResult: ...
    async def create_deal(self, input: t.CreateDealInput) -> t.CreateDealResult: ...
    async def create_task(self, input: t.CreateTaskInput) -> t.CreateTaskResult: ...
    async def get_contact(self, input: t.GetContactInput) -> t.GetContactResult: ...
    async def log_activity(self, input: t.LogActivityInput) -> t.LogActivityResult: ...
    async def move_deal_stage(self, input: t.MoveDealStageInput) -> t.MoveDealStageResult: ...
    async def search_contacts(self, input: t.SearchContactsInput) -> t.SearchContactsResult: ...
    async def update_deal(self, input: t.UpdateDealInput) -> t.UpdateDealResult: ...
    async def upsert_contact(self, input: t.UpsertContactInput) -> t.UpsertContactResult: ...


@dataclass(frozen=True)
class Deps:
    hubspot: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            "https://api.hubapi.com",
            auth=lambda: {"authorization": "Bearer " + required(self.env, "HUBSPOT_ACCESS_TOKEN")},
            label="HubSpot API",
        )

    async def upsert_contact(self, input: t.UpsertContactInput) -> Any:
        search = await self.http.call(
            "/crm/v3/objects/contacts/search",
            method="POST",
            body={
                "filterGroups": [
                    {
                        "filters": [
                            {"propertyName": "email", "operator": "EQ", "value": input["email"]}
                        ]
                    }
                ],
                "properties": ["email"],
                "limit": 1,
            },
        )
        rows = search.get("results") or []
        found = rows[0] if rows else None
        props = {"email": input["email"], **nullish(input.get("properties"), {})}
        if found is not None:
            data = await self.http.call(
                f"/crm/v3/objects/contacts/{enc(found['id'])}",
                method="PATCH",
                body={"properties": props},
            )
        else:
            data = await self.http.call(
                "/crm/v3/objects/contacts",
                method="POST",
                body={"properties": props, "associations": []},
            )
        return {"contactId": data["id"], "created": found is None}

    async def log_activity(self, input: t.LogActivityInput) -> Any:
        data = await self.http.call(
            "/crm/v3/objects/notes",
            method="POST",
            body={
                "properties": {"hs_note_body": input["note"], "hs_timestamp": now_iso()},
                "associations": association(input["contactId"], 202),
            },
        )
        return {"contactId": input["contactId"], "engagementId": data["id"]}

    async def create_deal(self, input: t.CreateDealInput) -> Any:
        props = {"dealname": input["name"]}
        if "amount" in input:
            props["amount"] = number_string(input["amount"])
        if "stage" in input:
            props["dealstage"] = input["stage"]
        data = await self.http.call(
            "/crm/v3/objects/deals",
            method="POST",
            body={"properties": props, "associations": association(input.get("contactId"), 3)},
        )
        return {"dealId": data["id"]}

    async def get_contact(self, input: t.GetContactInput) -> Any:
        params = (
            "?" + query({"properties": ",".join(input["properties"])})
            if input.get("properties") is not None
            else ""
        )
        return to_crm(
            await self.http.call(f"/crm/v3/objects/contacts/{enc(input['contactId'])}" + params)
        )

    async def search_contacts(self, input: t.SearchContactsInput) -> Any:
        body = {
            "limit": nullish(input.get("limit"), 10),
            **pick(input, "query", "filterGroups", "properties"),
        }
        data = await self.http.call("/crm/v3/objects/contacts/search", method="POST", body=body)
        return {"contacts": [to_crm(r) for r in nullish(data.get("results"), [])]}

    async def update_deal(self, input: t.UpdateDealInput) -> Any:
        return to_crm(
            await self.http.call(
                f"/crm/v3/objects/deals/{enc(input['dealId'])}",
                method="PATCH",
                body={"properties": input["properties"]},
            )
        )

    async def move_deal_stage(self, input: t.MoveDealStageInput) -> Any:
        return await self.update_deal(
            {"dealId": input["dealId"], "properties": {"dealstage": input["stage"]}}
        )

    async def create_company(self, input: t.CreateCompanyInput) -> Any:
        props = {
            **nullish(input.get("properties"), {}),
            "name": input["name"],
            **pick(input, "domain"),
        }
        data = await self.http.call(
            "/crm/v3/objects/companies",
            method="POST",
            body={"properties": props, "associations": []},
        )
        result = {"companyId": str(data["id"])}
        for k in ("name", "domain"):
            if k in (data.get("properties") or {}) or k in props:
                result[k] = nullish((data.get("properties") or {}).get(k), props.get(k))
        return result

    async def create_task(self, input: t.CreateTaskInput) -> Any:
        props = {
            "hs_task_subject": input["subject"],
            "hs_timestamp": nullish(input.get("timestamp"), now_iso()),
        }
        if "body" in input:
            props["hs_task_body"] = input["body"]
        data = await self.http.call(
            "/crm/v3/objects/tasks",
            method="POST",
            body={"properties": props, "associations": association(input.get("contactId"), 204)},
        )
        return {"taskId": str(data["id"])}

    async def add_to_list(self, input: t.AddToListInput) -> Any:
        data = await self.http.call(
            f"/crm/v3/lists/{enc(input['listId'])}/memberships/add",
            method="PUT",
            body=[input["contactId"]],
        )
        ids = (data or {}).get("recordsIdsAdded")
        return {
            "listId": input["listId"],
            "added": str(input["contactId"]) in [str(id) for id in ids]
            if isinstance(ids, list)
            else False,
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(hubspot=Client(http))


HubspotPort = Port
HubspotClient = Client
HubspotDeps = Deps
