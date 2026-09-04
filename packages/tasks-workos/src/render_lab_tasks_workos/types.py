"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class DirectoryUserDTOEmailsItem(TypedDict):
    primary: bool
    value: str


type JsonValue = str | float | bool | None | list[JsonValue] | dict[str, JsonValue]


class ListMetadata(TypedDict):
    before: str | None
    after: str | None


class PageInput(TypedDict):
    limit: NotRequired[float]
    before: NotRequired[str]
    after: NotRequired[str]


class OrganizationDTO(TypedDict):
    id: str
    name: str
    externalId: str | None
    domains: list[str]
    createdAt: str | None
    updatedAt: str | None


class CreateOrganizationInput(TypedDict):
    name: str
    externalId: NotRequired[str]
    domains: NotRequired[list[str]]


class UpdateOrganizationInput(TypedDict):
    organizationId: str
    name: NotRequired[str]
    externalId: NotRequired[str | None]
    domains: NotRequired[list[str]]


class InvitationDTO(TypedDict):
    id: str
    email: str
    state: str
    organizationId: str | None
    expiresAt: str | None
    createdAt: str | None


class CreateInvitationInput(TypedDict):
    email: str
    organizationId: NotRequired[str]
    expiresInDays: NotRequired[float]


class RevokeInvitationInput(TypedDict):
    invitationId: str


class RevokeInvitationResult(TypedDict):
    invitationId: str
    revoked: Literal[True]


class CreatePortalLinkInput(TypedDict):
    organizationId: str
    intent: (
        Literal["sso"] | Literal["dsync"] | Literal["log_streams"] | Literal["certificate_renewal"]
    )
    returnUrl: NotRequired[str]


class PortalLinkDTO(TypedDict):
    link: str
    expiresAt: str | None


class DirectoryDTO(TypedDict):
    id: str
    name: str
    type: str
    state: str
    organizationId: str | None
    domain: str | None


class DirectoryUserDTO(TypedDict):
    id: str
    directoryId: str
    organizationId: str | None
    idpId: str | None
    username: str | None
    firstName: str | None
    lastName: str | None
    emails: list[DirectoryUserDTOEmailsItem]
    state: str
    rawAttributes: dict[str, JsonValue]


class DirectoryGroupDTO(TypedDict):
    id: str
    directoryId: str
    organizationId: str | None
    name: str


class ListDirectoriesInput(PageInput):
    organizationId: NotRequired[str]


class GetDirectoryUserInput(TypedDict):
    directoryUserId: str


class ListDirectoryUsersInput(PageInput):
    directoryId: str


class ListDirectoryGroupsInput(PageInput):
    directoryId: str


class ListGroupUsersInput(PageInput):
    directoryGroupId: str


class Page[T](TypedDict):
    data: list[T]
    listMetadata: ListMetadata


class WorkOSEventDTO(TypedDict):
    id: str
    event: str
    createdAt: str
    data: JsonValue
    context: JsonValue | None


class ListEventsInput(PageInput):
    events: NotRequired[list[str]]
    organizationId: NotRequired[str]
    rangeStart: NotRequired[str]
    rangeEnd: NotRequired[str]
    order: NotRequired[Literal["asc"] | Literal["desc"] | Literal["normal"]]


class AwaitEventInput(TypedDict):
    after: NotRequired[str]
    rangeStart: NotRequired[str]
    events: list[str]
    organizationId: NotRequired[str]


class AwaitEventResult(TypedDict):
    event: WorkOSEventDTO
    cursor: str
