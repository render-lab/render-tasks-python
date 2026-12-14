"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
import re
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.bounded import MAX_TEXT_BYTES, validate_byte_limit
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

DEPLOY_FAILED = {"build_failed", "update_failed", "pre_deploy_failed", "canceled", "deactivated"}


def gate(status: str, ready: str, failed: set[str], wait: str, failure: str) -> None:
    if status != ready:
        raise ValueError(failure if status in failed else wait)


def service_dto(raw: Any) -> t.ServiceDTO:
    raw = raw or {}
    details = raw.get("serviceDetails") or {}
    return {
        "id": raw.get("id", ""),
        "name": raw.get("name", ""),
        "type": raw.get("type", ""),
        "runtime": nullish(details.get("env"), raw.get("runtime")),
        "region": nullish(details.get("region"), raw.get("region")),
        "plan": nullish(details.get("plan"), raw.get("plan")),
        "repositoryUrl": nullish(raw.get("repo"), raw.get("repositoryUrl")),
        "branch": raw.get("branch"),
        "createdAt": nullish(raw.get("createdAt"), raw.get("created_at", "")),
        "updatedAt": nullish(raw.get("updatedAt"), raw.get("updated_at", "")),
        "suspended": raw.get("suspended") == "suspended",
        "url": nullish(details.get("url"), details.get("internalAddress")),
        "dashboardUrl": raw.get("dashboardUrl"),
    }


def deploy_dto(service_id: str, raw: Any) -> t.DeployDTO:
    raw = raw or {}
    return {
        "id": raw.get("id", ""),
        "serviceId": service_id,
        "status": raw.get("status", "created"),
        "commitId": (raw.get("commit") or {}).get("id"),
        "createdAt": nullish(raw.get("createdAt"), raw.get("created_at", "")),
        "updatedAt": nullish(raw.get("updatedAt"), raw.get("updated_at", "")),
        "finishedAt": nullish(raw.get("finishedAt"), raw.get("finished_at")),
        "failureReason": nullish(raw.get("failureReason"), raw.get("failure_reason")),
    }


def subset_matches(actual: Any, desired: Mapping[str, Any]) -> bool:
    if not isinstance(actual, dict):
        return not desired
    return all(
        subset_matches(actual.get(k), v) if isinstance(v, dict) else k in actual and actual[k] == v
        for k, v in desired.items()
    )


def service_details(input: Mapping[str, Any], *, creating: bool = False) -> dict[str, Any]:
    details: dict[str, Any] = {}
    for key in ("plan", "preDeployCommand"):
        if input.get(key):
            details[key] = input[key]
    if input.get("runtime"):
        details["env"] = input["runtime"]
    if input["type"] != "static_site":
        if creating and input.get("region"):
            details["region"] = input["region"]
        if input.get("runtime") not in ("docker", "image") and not input.get("image"):
            # Creates require both fields. Leave omitted commands unmanaged on updates.
            commands = {
                k: input.get(k, "")
                for k in ("buildCommand", "startCommand")
                if creating or k in input
            }
            if commands:
                details["envSpecificDetails"] = commands
    if input["type"] == "web_service" and input.get("healthCheckPath"):
        details["healthCheckPath"] = input["healthCheckPath"]
    if input["type"] == "static_site":
        details["buildCommand"] = input["buildCommand"]
        details["publishPath"] = input["publishPath"]
    if input.get("image"):
        details["env"] = "image"
    if input.get("runtime") == "docker":
        docker = {
            k: input[k]
            for k in ("dockerfilePath", "dockerContext", "dockerCommand")
            if input.get(k)
        }
        if docker:
            details["envSpecificDetails"] = docker
    if input.get("disk"):
        details["disk"] = input["disk"]
    return details


class Port(Protocol):
    async def get_latest_deploy_id(self, service_id: str) -> str | None: ...
    async def get_deploy(self, service_id: str, deploy_id: str) -> t.DeployDTO: ...
    async def await_deploy(self, input: t.AwaitDeployInput) -> t.AwaitDeployResult: ...
    async def create_private_service(
        self, input: t.CreatePrivateServiceInput
    ) -> t.CreatePrivateServiceResult: ...
    async def create_project(self, input: t.CreateProjectInput) -> t.CreateProjectResult: ...
    async def delete_project(self, input: t.DeleteProjectInput) -> t.DeleteProjectResult: ...
    async def delete_resource(self, input: t.DeleteResourceInput) -> t.DeleteResourceResult: ...
    async def ensure_service(self, input: t.ProvisionServiceInput) -> t.EnsureServiceResult: ...
    async def get_deploy_diagnostics(
        self, input: t.GetDeployDiagnosticsInput
    ) -> t.DeployDiagnosticsResult: ...
    async def get_service(self, input: t.GetServiceInput) -> t.ServiceDTO: ...
    async def provision_key_value(self, input: t.ProvisionKeyValueInput) -> t.KeyValueDTO: ...
    async def provision_postgres(self, input: t.ProvisionPostgresInput) -> t.PostgresDTO: ...
    async def resume_service(self, input: t.ResumeServiceInput) -> t.ResumeServiceResult: ...
    async def scale_service(self, input: t.ScaleServiceInput) -> t.ScaleServiceResult: ...
    async def suspend_service(self, input: t.SuspendServiceInput) -> t.SuspendServiceResult: ...
    async def trigger_deploy(self, input: t.TriggerDeployInput) -> t.TriggerDeployResult: ...


@dataclass(frozen=True)
class Deps:
    render: Port
    ensure_service: Callable[[t.ProvisionServiceInput], Awaitable[t.EnsureServiceResult]] | None = (
        None
    )


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http, "https://api.render.com/v1", auth=self._auth, label="Render API"
        )

    def _auth(self) -> dict[str, str]:
        key = self.env.get("RENDER_API_KEY")
        if not key:
            raise ValueError(
                "RENDER_API_KEY is required for the render.* control-plane tasks "
                "(triggerDeploy, awaitDeploy, scaleService, suspend/resumeService, "
                "provisionPostgres/KeyValue, createPrivateService, getService)."
            )
        return {"authorization": f"Bearer {key}"}

    def _owner(self, input: Mapping[str, Any]) -> str:
        owner = nullish(input.get("ownerId"), self.env.get("RENDER_OWNER_ID"))
        if not owner:
            raise ValueError(
                "An ownerId is required to provision resources: "
                "pass { ownerId } or set RENDER_OWNER_ID."
            )
        return str(owner)

    async def _find(self, path: str, key: str, input: Mapping[str, Any]) -> Any:
        params = {"name": input["name"], "limit": "20"}
        if input.get("ownerId"):
            params["ownerId"] = input["ownerId"]
        items = await self.api.call(path + "?" + query(params))
        return (
            next((e.get(key, e) for e in items if e.get(key, e).get("name") == input["name"]), None)
            if isinstance(items, list)
            else None
        )

    async def get_latest_deploy_id(self, service_id: str) -> str | None:
        items = await self.api.call(f"/services/{enc(service_id)}/deploys?limit=1")
        return (
            items[0].get("deploy", items[0]).get("id")
            if isinstance(items, list) and items
            else None
        )

    def _source(self, input: Mapping[str, Any]) -> dict[str, Any]:
        return (
            {"image": {"ownerId": self._owner(input), "imagePath": input["image"]}}
            if input.get("image")
            else pick(input, "repo", "branch")
        )

    async def get_service(self, input: t.GetServiceInput) -> t.ServiceDTO:
        return service_dto(await self.api.call(f"/services/{enc(input['serviceId'])}"))

    async def get_deploy(self, service_id: str, deploy_id: str) -> t.DeployDTO:
        return deploy_dto(
            service_id, await self.api.call(f"/services/{enc(service_id)}/deploys/{enc(deploy_id)}")
        )

    async def trigger_deploy(self, input: t.TriggerDeployInput) -> t.TriggerDeployResult:
        body = {}
        if input.get("clearCache"):
            body["clearCache"] = "clear"
        if input.get("commitId"):
            body["commitId"] = input["commitId"]
        deploy = deploy_dto(
            input["serviceId"],
            await self.api.call(
                f"/services/{enc(input['serviceId'])}/deploys", method="POST", body=body
            ),
        )
        return {
            "serviceId": input["serviceId"],
            "deployId": deploy["id"],
            "status": deploy["status"],
        }

    async def await_deploy(self, input: t.AwaitDeployInput) -> t.AwaitDeployResult:
        status = (await self.get_deploy(input["serviceId"], input["deployId"]))["status"]
        live = status == "live"
        if not (input.get("returnOnFailure") and status in DEPLOY_FAILED):
            gate(
                status,
                "live",
                DEPLOY_FAILED,
                f"Deploy {input['deployId']} still in progress ({status})",
                f"Deploy {input['deployId']} failed ({status})",
            )
        return {
            "serviceId": input["serviceId"],
            "deployId": input["deployId"],
            "status": status,
            "live": live,
        }

    async def scale_service(self, input: t.ScaleServiceInput) -> t.ScaleServiceResult:
        if "numInstances" not in input and "plan" not in input:
            raise ValueError("render.scaleService requires at least one of { numInstances, plan }.")
        if "numInstances" in input:
            await self.api.call(
                f"/services/{enc(input['serviceId'])}/scale",
                method="POST",
                body={"numInstances": input["numInstances"]},
            )
        if "plan" in input:
            await self.api.call(
                f"/services/{enc(input['serviceId'])}",
                method="PATCH",
                body={"serviceDetails": {"plan": input["plan"]}},
            )
        return {
            "serviceId": input["serviceId"],
            "numInstances": input.get("numInstances"),
            "plan": input.get("plan"),
        }

    async def suspend_service(self, input: t.SuspendServiceInput) -> t.SuspendServiceResult:
        await self.api.call(f"/services/{enc(input['serviceId'])}/suspend", method="POST")
        return {"serviceId": input["serviceId"], "suspended": True}

    async def resume_service(self, input: t.ResumeServiceInput) -> t.ResumeServiceResult:
        await self.api.call(f"/services/{enc(input['serviceId'])}/resume", method="POST")
        return {"serviceId": input["serviceId"], "suspended": False}

    async def _provision_data(
        self, input: Mapping[str, Any], path: str, key: str, label: str
    ) -> Any:
        raw = await self._find(path, key, input)
        if raw is None:
            body = {
                **pick(
                    input,
                    "name",
                    "plan",
                    "region",
                    "databaseName",
                    "databaseUser",
                    "environmentId",
                    "maxmemoryPolicy",
                ),
                "ownerId": self._owner(input),
            }
            if key == "postgres":
                body["version"] = nullish(input.get("version"), "18")
            raw = await self.api.call(path, method="POST", body=body)
        dto = {
            "id": raw.get("id", ""),
            "name": raw.get("name", ""),
            "status": raw.get("status", "unknown"),
            "plan": raw.get("plan"),
            "region": raw.get("region"),
        }
        gate(
            dto["status"],
            "available",
            {"unavailable", "recovery_failed"},
            f'{label} "{input["name"]}" still provisioning (undefined)',
            f'{label} "{input["name"]}" provisioning failed (undefined)',
        )
        return dto

    async def provision_postgres(self, input: t.ProvisionPostgresInput) -> t.PostgresDTO:
        return cast(
            t.PostgresDTO, await self._provision_data(input, "/postgres", "postgres", "Postgres")
        )

    async def provision_key_value(self, input: t.ProvisionKeyValueInput) -> t.KeyValueDTO:
        return cast(
            t.KeyValueDTO, await self._provision_data(input, "/key-value", "keyValue", "Key Value")
        )

    async def create_private_service(
        self, input: t.CreatePrivateServiceInput
    ) -> t.CreatePrivateServiceResult:
        if not input.get("repo") and not input.get("image"):
            raise ValueError(
                "render.createPrivateService requires a source: "
                "pass { repo } (+ optional branch) or { image }."
            )
        existing = await self._find("/services", "service", input)
        if existing is not None:
            service = service_dto(existing)
            deploy_id = await self.get_latest_deploy_id(service["id"])
        else:
            details: dict[str, Any] = pick(input, "plan")
            if input.get("image"):
                details["env"] = "image"
            created = await self.api.call(
                "/services",
                method="POST",
                body={
                    **pick(input, "name", "region", "envVars"),
                    "type": "private_service",
                    "ownerId": self._owner(input),
                    **self._source(input),
                    "serviceDetails": details,
                },
            )
            service = service_dto(created.get("service", created))
            deploy_id = nullish(created.get("deployId"), (created.get("deploy") or {}).get("id"))
        status: t.DeployStatus = "created"
        if deploy_id:
            status = (await self.get_deploy(service["id"], deploy_id))["status"]
        gate(
            status,
            "live",
            DEPLOY_FAILED,
            f'Private service "{input["name"]}" still deploying (created)',
            f'Private service "{input["name"]}" deploy failed (created)',
        )
        return {
            "serviceId": service["id"],
            "name": input["name"],
            "status": status,
            "live": True,
            "url": service["url"],
        }

    async def ensure_service(self, input: t.ProvisionServiceInput) -> t.EnsureServiceResult:
        existing = await self._find("/services", "service", input)
        desired = service_details(input, creating=existing is None)
        if existing is not None:
            service = service_dto(existing)
            problems = []
            if service["type"] != input["type"]:
                problems.append(f"type is {service['type']}")
            if (
                input.get("runtime")
                and service.get("runtime")
                and service["runtime"] != input.get("runtime")
            ):
                problems.append(f"runtime is {service['runtime']}")
            if problems:
                raise ValueError(
                    f"Existing service {input['name']} is incompatible: {', '.join(problems)}."
                )
            if not subset_matches(existing.get("serviceDetails"), desired):
                await self.api.call(
                    f"/services/{enc(service['id'])}",
                    method="PATCH",
                    body={"serviceDetails": desired},
                )
                if "envVars" in input and input["envVars"] is not None:
                    await self.api.call(
                        f"/services/{enc(service['id'])}/env-vars",
                        method="PUT",
                        body=input["envVars"],
                    )
                deploy = await self.api.call(
                    f"/services/{enc(service['id'])}/deploys", method="POST", body={}
                )
                deploy_id = nullish(deploy.get("id"), (deploy.get("deploy") or {}).get("id"))
            else:
                deploy_id = await self.get_latest_deploy_id(service["id"])
            return {"service": service, "deployId": deploy_id, "created": False}
        body = {
            **pick(input, "type", "name", "rootDir", "envVars", "environmentId"),
            "ownerId": self._owner(input),
            **self._source(input),
            "serviceDetails": desired,
        }
        if "autoDeploy" in input:
            body["autoDeployTrigger"] = "commit" if input["autoDeploy"] else "off"
        created = await self.api.call("/services", method="POST", body=body)
        return {
            "service": service_dto(created.get("service", created)),
            "deployId": nullish(created.get("deployId"), (created.get("deploy") or {}).get("id")),
            "created": True,
        }

    async def create_project(self, input: t.CreateProjectInput) -> t.CreateProjectResult:
        owner = self._owner(input)
        project = await self._find("/projects", "project", {**input, "ownerId": owner})
        if project is None:
            project = await self.api.call(
                "/projects",
                method="POST",
                body={
                    "name": input["name"],
                    "ownerId": owner,
                    "environments": [{"name": nullish(input.get("environmentName"), "production")}],
                },
            )
        envs = project.get("environmentIds") or project.get("environments") or []
        environment = (
            (envs[0].get("id") if isinstance(envs[0], dict) else envs[0]) if envs else None
        )
        if not environment:
            raise ValueError(
                f'Render project "{project.get("name", project.get("id", "?"))}" '
                "has no environment to place resources in."
            )
        return {
            "project": {"id": project.get("id", ""), "name": project.get("name", "")},
            "environmentId": environment,
        }

    async def _delete(self, path: str) -> bool:
        try:
            await self.api.call(path, method="DELETE")
        except ApiError as error:
            if error.status == 404:
                return True
            raise
        return False

    async def delete_project(self, input: t.DeleteProjectInput) -> t.DeleteProjectResult:
        missing = await self._delete(f"/projects/{enc(input['projectId'])}")
        return {"projectId": input["projectId"], "deleted": True, "alreadyMissing": missing}

    async def delete_resource(self, input: t.DeleteResourceInput) -> t.DeleteResourceResult:
        paths = {
            "service": "services",
            "postgres": "postgres",
            "keyValue": "key-value",
            "disk": "disks",
        }
        missing = await self._delete(f"/{paths[input['kind']]}/{enc(input['id'])}")
        return {
            "kind": input["kind"],
            "id": input["id"],
            "deleted": True,
            "alreadyMissing": missing,
        }

    async def get_deploy_diagnostics(
        self, input: t.GetDeployDiagnosticsInput
    ) -> t.DeployDiagnosticsResult:
        deploy = await self.get_deploy(input["serviceId"], input["deployId"])
        max_lines = int(nullish(input.get("maxLines"), 200))
        maximum = validate_byte_limit(nullish(input.get("maxBytes"), 128000), MAX_TEXT_BYTES)
        params: dict[str, Any] = {"ownerId": input["ownerId"], "resource": input["serviceId"]}
        if deploy.get("createdAt"):
            params["startTime"] = deploy["createdAt"]
        params["limit"] = max_lines
        raw = await self.api.call("/logs?" + query(params))
        entries = raw if isinstance(raw, list) else raw.get("logs", raw.get("results", []))
        lines: list[t.LogLineDTO] = []
        used = 0
        truncated = len(entries) > max_lines
        for entry in entries[:max_lines]:
            if lines and used >= maximum:
                truncated = True
                break
            message = re.sub(
                r"\x1B\[[0-?]*[ -/]*[@-~]",
                "",
                js_string(nullish(entry.get("message"), entry.get("text", ""))),
            )
            budget = max(0, maximum - used - (1 if lines else 0))
            clipped = message.encode()[:budget].decode("utf-8", errors="ignore")
            truncated |= clipped != message
            lines.append(
                {
                    "timestamp": nullish(entry.get("timestamp"), entry.get("time", "")),
                    "resourceId": nullish(entry.get("resourceId"), entry.get("resource_id", "")),
                    "level": entry.get("level", ""),
                    "type": entry.get("type", ""),
                    "message": clipped,
                }
            )
            used += len(clipped.encode()) + (1 if len(lines) > 1 else 0)
            if truncated and used >= maximum:
                break
        return {
            "deploy": {
                "id": deploy["id"],
                "serviceId": deploy["serviceId"],
                "status": deploy["status"],
                "commitId": deploy["commitId"],
                "createdAt": deploy.get("createdAt", ""),
                "updatedAt": deploy.get("updatedAt", ""),
                "finishedAt": deploy.get("finishedAt"),
            },
            "logs": lines,
            "failureReason": deploy.get("failureReason"),
            "truncated": truncated,
            "nextStartTime": None
            if isinstance(raw, list)
            else nullish(raw.get("nextStartTime"), raw.get("next_start_time")),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(render=Client(http))


RenderPort = Port
RenderClient = Client
RenderDeps = Deps
