"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class DeployDiagnosticsResultDeploy(TypedDict):
    id: str
    serviceId: str
    status: DeployStatus
    commitId: str | None
    createdAt: str
    updatedAt: str
    finishedAt: str | None


class DeleteResourceInputValueVariant4(TypedDict):
    kind: Literal["disk"]
    id: str


class DeleteResourceInputValueVariant3(TypedDict):
    kind: Literal["keyValue"]
    id: str


class DeleteResourceInputValueVariant2(TypedDict):
    kind: Literal["postgres"]
    id: str


class DeleteResourceInputValueVariant1(TypedDict):
    kind: Literal["service"]
    id: str


class CreatePrivateServiceInputEnvVarsItem(TypedDict):
    key: str
    value: str


type DeployStatus = (
    Literal["created"]
    | Literal["queued"]
    | Literal["build_in_progress"]
    | Literal["update_in_progress"]
    | Literal["pre_deploy_in_progress"]
    | Literal["live"]
    | Literal["build_failed"]
    | Literal["update_failed"]
    | Literal["pre_deploy_failed"]
    | Literal["canceled"]
    | Literal["deactivated"]
)

type ResourceStatus = (
    Literal["creating"]
    | Literal["available"]
    | Literal["unavailable"]
    | Literal["suspended"]
    | Literal["maintenance_in_progress"]
    | Literal["recovery_in_progress"]
    | Literal["recovery_failed"]
    | Literal["unknown"]
)

type RenderServiceType = (
    Literal["web_service"]
    | Literal["private_service"]
    | Literal["background_worker"]
    | Literal["static_site"]
)


class ServiceDTO(TypedDict):
    id: str
    name: str
    type: str
    runtime: NotRequired[str | None]
    region: NotRequired[str | None]
    plan: NotRequired[str | None]
    repositoryUrl: NotRequired[str | None]
    branch: NotRequired[str | None]
    createdAt: NotRequired[str]
    updatedAt: NotRequired[str]
    suspended: bool
    url: str | None
    dashboardUrl: str | None


class DeployDTO(TypedDict):
    id: str
    serviceId: str
    status: DeployStatus
    commitId: str | None
    createdAt: NotRequired[str]
    updatedAt: NotRequired[str]
    finishedAt: NotRequired[str | None]
    failureReason: NotRequired[str | None]


class PostgresDTO(TypedDict):
    id: str
    name: str
    status: ResourceStatus
    plan: str | None
    region: str | None


class KeyValueDTO(TypedDict):
    id: str
    name: str
    status: ResourceStatus
    plan: str | None
    region: str | None


class ProjectDTO(TypedDict):
    id: str
    name: str


class EnvironmentVariableInput(TypedDict):
    key: str
    value: str


class DiskInput(TypedDict):
    name: str
    mountPath: str
    sizeGB: float


class DiskDTO(DiskInput):
    id: str
    ownerId: NotRequired[str]
    serviceId: str
    createdAt: NotRequired[str]
    updatedAt: NotRequired[str]


class TriggerDeployInput(TypedDict):
    serviceId: str
    clearCache: NotRequired[bool]
    commitId: NotRequired[str]


class TriggerDeployResult(TypedDict):
    serviceId: str
    deployId: str
    status: DeployStatus


class AwaitDeployInput(TypedDict):
    returnOnFailure: NotRequired[bool]
    serviceId: str
    deployId: str


class AwaitDeployResult(TypedDict):
    serviceId: str
    deployId: str
    status: DeployStatus
    live: bool


class ScaleServiceInput(TypedDict):
    serviceId: str
    numInstances: NotRequired[float]
    plan: NotRequired[str]


class ScaleServiceResult(TypedDict):
    serviceId: str
    numInstances: float | None
    plan: str | None


class SuspendServiceInput(TypedDict):
    serviceId: str


class SuspendServiceResult(TypedDict):
    serviceId: str
    suspended: bool


class ResumeServiceInput(TypedDict):
    serviceId: str


class ResumeServiceResult(TypedDict):
    serviceId: str
    suspended: bool


class ProvisionPostgresInput(TypedDict):
    name: str
    ownerId: NotRequired[str]
    plan: NotRequired[str]
    region: NotRequired[str]
    version: NotRequired[str]
    databaseName: NotRequired[str]
    databaseUser: NotRequired[str]
    environmentId: NotRequired[str]


class ProvisionKeyValueInput(TypedDict):
    name: str
    ownerId: NotRequired[str]
    plan: NotRequired[str]
    region: NotRequired[str]
    maxmemoryPolicy: NotRequired[str]
    environmentId: NotRequired[str]


class CreatePrivateServiceInput(TypedDict):
    name: str
    ownerId: NotRequired[str]
    region: NotRequired[str]
    plan: NotRequired[str]
    repo: NotRequired[str]
    branch: NotRequired[str]
    image: NotRequired[str]
    envVars: NotRequired[list[CreatePrivateServiceInputEnvVarsItem]]


class CreatePrivateServiceResult(TypedDict):
    serviceId: str
    name: str
    status: DeployStatus
    live: bool
    url: str | None


class GetServiceInput(TypedDict):
    serviceId: str


class CommonProvisionServiceInput(TypedDict):
    name: str
    ownerId: NotRequired[str]
    region: NotRequired[str]
    plan: NotRequired[str]
    repo: NotRequired[str]
    branch: NotRequired[str]
    rootDir: NotRequired[str]
    preDeployCommand: NotRequired[str]
    autoDeploy: NotRequired[bool]
    envVars: NotRequired[list[EnvironmentVariableInput]]
    environmentId: NotRequired[str]


class BaseProvisionServiceInput(CommonProvisionServiceInput):
    buildCommand: NotRequired[str]
    disk: NotRequired[DiskInput]


class DockerBuildInput(TypedDict):
    dockerfilePath: NotRequired[str]
    dockerContext: NotRequired[str]
    dockerCommand: NotRequired[str]


class WebServiceInput(BaseProvisionServiceInput, DockerBuildInput):
    type: Literal["web_service"]
    runtime: str
    startCommand: str
    healthCheckPath: NotRequired[str]


class PrivateServiceInput(BaseProvisionServiceInput, DockerBuildInput):
    type: Literal["private_service"]
    runtime: NotRequired[str]
    startCommand: NotRequired[str]
    image: NotRequired[str]


class BackgroundWorkerInput(BaseProvisionServiceInput, DockerBuildInput):
    type: Literal["background_worker"]
    runtime: str
    startCommand: str


class StaticSiteInput(CommonProvisionServiceInput):
    type: Literal["static_site"]
    buildCommand: str
    publishPath: str


type ProvisionServiceInput = (
    WebServiceInput | PrivateServiceInput | BackgroundWorkerInput | StaticSiteInput
)


class EnsureServiceResult(TypedDict):
    service: ServiceDTO
    deployId: str | None
    created: bool


class ProvisionServiceResult(TypedDict):
    service: ServiceDTO
    created: bool
    deployId: str | None
    status: DeployStatus
    live: bool


type DeleteResourceInput = (
    DeleteResourceInputValueVariant1
    | DeleteResourceInputValueVariant2
    | DeleteResourceInputValueVariant3
    | DeleteResourceInputValueVariant4
)


class DeleteResourceResult(TypedDict):
    kind: Literal["service", "postgres", "keyValue", "disk"]
    id: str
    deleted: Literal[True]
    alreadyMissing: bool


class CreateProjectInput(TypedDict):
    name: str
    ownerId: NotRequired[str]
    environmentName: NotRequired[str]


class CreateProjectResult(TypedDict):
    project: ProjectDTO
    environmentId: str


class DeleteProjectInput(TypedDict):
    projectId: str


class DeleteProjectResult(TypedDict):
    projectId: str
    deleted: Literal[True]
    alreadyMissing: bool


class LogLineDTO(TypedDict):
    timestamp: str
    resourceId: str
    level: str
    type: str
    message: str


class GetDeployDiagnosticsInput(TypedDict):
    serviceId: str
    deployId: str
    ownerId: str
    maxBytes: NotRequired[float]
    maxLines: NotRequired[float]


class DeployDiagnosticsResult(TypedDict):
    deploy: DeployDiagnosticsResultDeploy
    logs: list[LogLineDTO]
    failureReason: str | None
    truncated: bool
    nextStartTime: str | None
