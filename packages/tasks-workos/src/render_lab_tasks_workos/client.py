"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import math
import os
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast
from urllib.parse import urlencode

import httpx
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    required,
)

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def remap(input: Mapping[str, Any], names: Mapping[str, str]) -> dict[str, Any]:
    return {target: input[key] for key, target in names.items() if key in input}


def qs(values: Mapping[str, Any]) -> str:
    pairs = [
        (k, js_string(item))
        for k, v in values.items()
        for item in (v if isinstance(v, list) else [v])
    ]
    return "?" + urlencode(pairs) if pairs else ""


def validate_page(input: Mapping[str, Any]) -> None:
    if "before" in input and "after" in input:
        raise ValueError("Provide either `before` or `after`, not both.")
    if "limit" in input:
        n = input["limit"]
        if (
            isinstance(n, bool)
            or not isinstance(n, (int, float))
            or not math.isfinite(n)
            or not 1 <= n <= 100
            or int(n) != n
        ):
            raise ValueError("`limit` must be an integer from 1 through 100.")


def org_body(input: Mapping[str, Any]) -> dict[str, Any]:
    body = remap(input, {"name": "name", "externalId": "external_id"})
    if "domains" in input:
        body["domain_data"] = [{"domain": d, "state": "verified"} for d in input["domains"]]
    return body


def organization(value: Any) -> t.OrganizationDTO:
    row = obj(value)
    return {
        "id": nullish(row.get("id"), ""),
        "name": nullish(row.get("name"), ""),
        "externalId": row.get("external_id"),
        "domains": [
            d if isinstance(d, str) else nullish(obj(d).get("domain"), "")
            for d in array(row.get("domains"))
        ],
        "createdAt": row.get("created_at"),
        "updatedAt": row.get("updated_at"),
    }


def directory(value: Any) -> t.DirectoryDTO:
    row = obj(value)
    return {
        "id": nullish(row.get("id"), ""),
        "name": nullish(row.get("name"), ""),
        "type": nullish(row.get("type"), ""),
        "state": nullish(row.get("state"), ""),
        "organizationId": row.get("organization_id"),
        "domain": row.get("domain"),
    }


def directory_user(value: Any) -> t.DirectoryUserDTO:
    row = obj(value)
    return {
        "id": nullish(row.get("id"), ""),
        "directoryId": nullish(row.get("directory_id"), ""),
        "organizationId": row.get("organization_id"),
        "idpId": row.get("idp_id"),
        "username": row.get("username"),
        "firstName": row.get("first_name"),
        "lastName": row.get("last_name"),
        "emails": [
            {"primary": obj(e).get("primary") is True, "value": nullish(obj(e).get("value"), "")}
            for e in array(row.get("emails"))
        ],
        "state": nullish(row.get("state"), ""),
        "rawAttributes": nullish(row.get("raw_attributes"), {}),
    }


def directory_group(value: Any) -> t.DirectoryGroupDTO:
    row = obj(value)
    return {
        "id": nullish(row.get("id"), ""),
        "directoryId": nullish(row.get("directory_id"), ""),
        "organizationId": row.get("organization_id"),
        "name": nullish(row.get("name"), ""),
    }


def event(value: Any) -> t.WorkOSEventDTO:
    row = obj(value)
    return {
        "id": nullish(row.get("id"), ""),
        "event": nullish(row.get("event"), ""),
        "createdAt": nullish(row.get("created_at"), ""),
        "data": row.get("data"),
        "context": row.get("context"),
    }


def page(value: Any, mapper: Callable[[Any], Any]) -> dict[str, Any]:
    row = obj(value)
    meta = obj(row.get("list_metadata"))
    return {
        "data": [mapper(v) for v in array(row.get("data"))],
        "listMetadata": {"before": meta.get("before"), "after": meta.get("after")},
    }


class Port(Protocol):
    async def await_event(self, input: t.AwaitEventInput) -> t.AwaitEventResult: ...
    async def create_invitation(self, input: t.CreateInvitationInput) -> t.InvitationDTO: ...
    async def create_organization(self, input: t.CreateOrganizationInput) -> t.OrganizationDTO: ...
    async def create_portal_link(self, input: t.CreatePortalLinkInput) -> t.PortalLinkDTO: ...
    async def get_directory_user(self, input: t.GetDirectoryUserInput) -> t.DirectoryUserDTO: ...
    async def list_directories(self, input: t.ListDirectoriesInput) -> t.Page[t.DirectoryDTO]: ...
    async def list_directory_groups(
        self, input: t.ListDirectoryGroupsInput
    ) -> t.Page[t.DirectoryGroupDTO]: ...
    async def list_directory_users(
        self, input: t.ListDirectoryUsersInput
    ) -> t.Page[t.DirectoryUserDTO]: ...
    async def list_events(self, input: t.ListEventsInput) -> t.Page[t.WorkOSEventDTO]: ...
    async def list_group_users(
        self, input: t.ListGroupUsersInput
    ) -> t.Page[t.DirectoryUserDTO]: ...
    async def revoke_invitation(
        self, input: t.RevokeInvitationInput
    ) -> t.RevokeInvitationResult: ...
    async def update_organization(self, input: t.UpdateOrganizationInput) -> t.OrganizationDTO: ...


@dataclass(frozen=True)
class Deps:
    workos: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            "https://api.workos.com",
            auth=lambda: {"authorization": "Bearer " + required(self.env, "WORKOS_API_KEY")},
            label="WorkOS API",
        )

    async def create_organization(self, input: t.CreateOrganizationInput) -> t.OrganizationDTO:
        return organization(
            await self.api.call("/organizations", method="POST", body=org_body(input))
        )

    async def update_organization(self, input: t.UpdateOrganizationInput) -> t.OrganizationDTO:
        body = org_body(input)
        if not body:
            raise ValueError("updateOrganization requires at least one field to change.")
        return organization(
            await self.api.call(
                "/organizations/" + enc(input["organizationId"]), method="PATCH", body=body
            )
        )

    async def create_invitation(self, input: t.CreateInvitationInput) -> t.InvitationDTO:
        body = remap(
            input,
            {
                "email": "email",
                "organizationId": "organization_id",
                "expiresInDays": "expires_in_days",
            },
        )
        row = obj(await self.api.call("/user_management/invitations", method="POST", body=body))
        return {
            "id": nullish(row.get("id"), ""),
            "email": nullish(row.get("email"), ""),
            "state": nullish(row.get("state"), ""),
            "organizationId": row.get("organization_id"),
            "expiresAt": row.get("expires_at"),
            "createdAt": row.get("created_at"),
        }

    async def revoke_invitation(self, input: t.RevokeInvitationInput) -> t.RevokeInvitationResult:
        try:
            await self.api.call(
                "/user_management/invitations/" + enc(input["invitationId"]),
                method="DELETE",
                response_type="text",
            )
        except ApiError as error:
            if error.status != 404:
                raise
        return {"invitationId": input["invitationId"], "revoked": True}

    async def create_portal_link(self, input: t.CreatePortalLinkInput) -> t.PortalLinkDTO:
        row = obj(
            await self.api.call(
                "/portal/generate_link",
                method="POST",
                body=remap(
                    input,
                    {
                        "organizationId": "organization",
                        "intent": "intent",
                        "returnUrl": "return_url",
                    },
                ),
            )
        )
        return {"link": nullish(row.get("link"), ""), "expiresAt": row.get("expires_at")}

    async def list_directories(self, input: t.ListDirectoriesInput) -> t.Page[t.DirectoryDTO]:
        validate_page(input)
        row = await self.api.call(
            "/directories"
            + qs(
                remap(
                    input,
                    {
                        "organizationId": "organization_id",
                        "limit": "limit",
                        "before": "before",
                        "after": "after",
                    },
                )
            )
        )
        return cast(t.Page[t.DirectoryDTO], page(row, directory))

    async def get_directory_user(self, input: t.GetDirectoryUserInput) -> t.DirectoryUserDTO:
        return directory_user(
            await self.api.call("/directory_users/" + enc(input["directoryUserId"]))
        )

    async def list_directory_users(
        self, input: t.ListDirectoryUsersInput
    ) -> t.Page[t.DirectoryUserDTO]:
        validate_page(input)
        row = await self.api.call(
            "/directory_users"
            + qs(
                remap(
                    input,
                    {
                        "directoryId": "directory",
                        "limit": "limit",
                        "before": "before",
                        "after": "after",
                    },
                )
            )
        )
        return cast(t.Page[t.DirectoryUserDTO], page(row, directory_user))

    async def list_directory_groups(
        self, input: t.ListDirectoryGroupsInput
    ) -> t.Page[t.DirectoryGroupDTO]:
        validate_page(input)
        row = await self.api.call(
            "/directory_groups"
            + qs(
                remap(
                    input,
                    {
                        "directoryId": "directory",
                        "limit": "limit",
                        "before": "before",
                        "after": "after",
                    },
                )
            )
        )
        return cast(t.Page[t.DirectoryGroupDTO], page(row, directory_group))

    async def list_group_users(self, input: t.ListGroupUsersInput) -> t.Page[t.DirectoryUserDTO]:
        validate_page(input)
        row = await self.api.call(
            "/directory_groups/"
            + enc(input["directoryGroupId"])
            + "/users"
            + qs(pick(input, "limit", "before", "after"))
        )
        return cast(t.Page[t.DirectoryUserDTO], page(row, directory_user))

    async def _events(self, input: Mapping[str, Any]) -> t.Page[t.WorkOSEventDTO]:
        row = await self.api.call(
            "/events"
            + qs(
                remap(
                    input,
                    {
                        "events": "events",
                        "organizationId": "organization_id",
                        "rangeStart": "range_start",
                        "rangeEnd": "range_end",
                        "order": "order",
                        "limit": "limit",
                        "after": "after",
                    },
                )
            )
        )
        return cast(t.Page[t.WorkOSEventDTO], page(row, event))

    async def list_events(self, input: t.ListEventsInput) -> t.Page[t.WorkOSEventDTO]:
        validate_page(input)
        if "after" in input and "rangeStart" in input:
            raise ValueError("Provide either `after` or `rangeStart`, not both.")
        return await self._events(input)

    async def await_event(self, input: t.AwaitEventInput) -> t.AwaitEventResult:
        if not input["events"]:
            raise ValueError("awaitEvent requires at least one event type.")
        result = await self._events(
            {
                **pick(input, "events", "organizationId", "after", "rangeStart"),
                "order": "asc",
                "limit": 100,
            }
        )
        if not result["data"]:
            raise RuntimeError("No matching WorkOS event after cursor yet")
        event = result["data"][0]
        return {"event": event, "cursor": event["id"]}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(workos=Client(http))


WorkosPort = Port
WorkosClient = Client
WorkosDeps = Deps
