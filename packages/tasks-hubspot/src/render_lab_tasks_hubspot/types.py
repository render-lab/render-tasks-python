"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import NotRequired, TypedDict


class UpsertContactInput(TypedDict):
    email: str
    properties: NotRequired[dict[str, str]]


class UpsertContactResult(TypedDict):
    contactId: str
    created: bool


class LogActivityInput(TypedDict):
    contactId: str
    note: str


class LogActivityResult(TypedDict):
    contactId: str
    engagementId: str


class CreateDealInput(TypedDict):
    name: str
    amount: NotRequired[float]
    stage: NotRequired[str]
    contactId: NotRequired[str]


class CreateDealResult(TypedDict):
    dealId: str
    url: NotRequired[str]


class CrmObjectDTO(TypedDict):
    id: str
    properties: dict[str, str | None]
    createdAt: NotRequired[str]
    updatedAt: NotRequired[str]


type ContactDTO = CrmObjectDTO

type DealDTO = CrmObjectDTO


class GetContactInput(TypedDict):
    contactId: str
    properties: NotRequired[list[str]]


type GetContactResult = ContactDTO


class SearchFilter(TypedDict):
    propertyName: str
    operator: str
    value: NotRequired[str]
    values: NotRequired[list[str]]


class SearchFilterGroup(TypedDict):
    filters: list[SearchFilter]


class SearchContactsInput(TypedDict):
    query: NotRequired[str]
    filterGroups: NotRequired[list[SearchFilterGroup]]
    properties: NotRequired[list[str]]
    limit: NotRequired[float]


class SearchContactsResult(TypedDict):
    contacts: list[ContactDTO]


class UpdateDealInput(TypedDict):
    dealId: str
    properties: dict[str, str]


type UpdateDealResult = DealDTO


class MoveDealStageInput(TypedDict):
    dealId: str
    stage: str


type MoveDealStageResult = DealDTO


class CreateCompanyInput(TypedDict):
    name: str
    domain: NotRequired[str]
    properties: NotRequired[dict[str, str]]


class CreateCompanyResult(TypedDict):
    companyId: str
    name: NotRequired[str]
    domain: NotRequired[str]


class CreateTaskInput(TypedDict):
    subject: str
    body: NotRequired[str]
    timestamp: NotRequired[str]
    contactId: NotRequired[str]


class CreateTaskResult(TypedDict):
    taskId: str


class AddToListInput(TypedDict):
    listId: str
    contactId: str


class AddToListResult(TypedDict):
    listId: str
    added: bool
