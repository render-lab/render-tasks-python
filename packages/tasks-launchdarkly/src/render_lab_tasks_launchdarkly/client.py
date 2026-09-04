"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import math
import os
import re
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.http import (
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    required,
)

from . import types as t

BETA = {"LD-API-Version": "beta"}


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def text(value: Any, fallback: str = "") -> str:
    return value if isinstance(value, str) else fallback


def weights(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return {r["variationId"]: r["weight"] for r in rows}


def flag_path(input: Mapping[str, Any]) -> str:
    return "/flags/" + enc(input["projectKey"]) + "/" + enc(input["flagKey"])


def env_path(input: Mapping[str, Any]) -> str:
    return (
        "/projects/"
        + enc(input["projectKey"])
        + "/flags/"
        + enc(input["flagKey"])
        + "/environments/"
        + enc(input["environmentKey"])
    )


def instruction(input: t.FlagInstruction) -> dict[str, Any]:
    kind = input["kind"]
    if kind in ("turnFlagOn", "turnFlagOff"):
        return {"kind": kind}
    if input["kind"] == "updateFallthroughVariation":
        return {"kind": "updateFallthroughVariationOrRollout", "variationId": input["variationId"]}
    if input["kind"] == "updateFallthroughRollout":
        return {
            "kind": "updateFallthroughVariationOrRollout",
            "rolloutWeights": weights(input["rollout"]),
        }
    return {
        "kind": "addTargets" if kind == "addIncludedTarget" else "removeTargets",
        **pick(input, "variationId", "values", "contextKind"),
    }


def flag(value: Any) -> t.FeatureFlagDTO:
    row = obj(value)
    variations: list[t.FlagVariation] = [
        {
            "id": text(v.get("_id")),
            "value": v.get("value")
            if v.get("value") is None or isinstance(v.get("value"), (str, int, float, bool))
            else None,
            "name": v.get("name") if isinstance(v.get("name"), str) else None,
            "description": v.get("description") if isinstance(v.get("description"), str) else None,
        }
        for v in array(row.get("variations"))
    ]
    environments: dict[str, t.FlagEnvironment] = {
        k: {
            "on": obj(v).get("on") is True,
            "version": obj(v)["_version"]
            if numeric(obj(v).get("_version"))
            else obj(v)["version"]
            if numeric(obj(v).get("version"))
            else 0,
        }
        for k, v in obj(row.get("environments")).items()
    }
    return {
        "key": text(row.get("key")),
        "name": text(row.get("name")),
        "description": text(row.get("description")),
        "kind": "multivariate" if row.get("kind") == "multivariate" else "boolean",
        "temporary": row.get("temporary") is True,
        "archived": row.get("archived") is True,
        "variations": variations,
        "environments": environments,
    }


def iso(value: Any) -> str | None:
    if numeric(value) and math.isfinite(value):
        return (
            datetime.fromtimestamp(value / 1000, UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z")
        )
    return value if isinstance(value, str) and value else None


def approval_status(value: Any) -> t.ApprovalStatus:
    return (
        cast(t.ApprovalStatus, value)
        if value in ("completed", "failed", "scheduled")
        else "pending"
    )


def approval(value: Any) -> t.ApprovalRequestDTO:
    row = obj(value)
    return {
        "id": text(row.get("_id"), text(row.get("id"))),
        "projectKey": text(row.get("_projectKey"), text(row.get("projectKey"))),
        "flagKey": text(row.get("_flagKey"), text(row.get("flagKey"))),
        "environmentKey": text(row.get("_environmentKey"), text(row.get("environmentKey"))),
        "description": text(row.get("description")),
        "reviewStatus": row["reviewStatus"]
        if row.get("reviewStatus") in ("approved", "declined")
        else "pending",
        "status": approval_status(row.get("status")),
        "creationDate": iso(row.get("creationDate")),
        "executionDate": iso(nullish(row.get("executionDate"), row.get("appliedDate"))),
    }


class Port(Protocol):
    async def add_flag_target(self, input: t.AddFlagTargetInput) -> t.FeatureFlagDTO: ...
    async def apply_approval_request(
        self, input: t.ApplyApprovalRequestInput
    ) -> t.ApplyApprovalRequestResult: ...
    async def await_approval(self, input: t.AwaitApprovalInput) -> t.AwaitApprovalResult: ...
    async def create_approval_request(
        self, input: t.CreateApprovalRequestInput
    ) -> t.ApprovalRequestDTO: ...
    async def create_flag(self, input: t.CreateFlagInput) -> t.FeatureFlagDTO: ...
    async def get_approval_request(
        self, input: t.GetApprovalRequestInput
    ) -> t.ApprovalRequestDTO: ...
    async def get_flag(self, input: t.GetFlagInput) -> t.FeatureFlagDTO: ...
    async def remove_flag_target(self, input: t.RemoveFlagTargetInput) -> t.FeatureFlagDTO: ...
    async def review_approval_request(
        self, input: t.ReviewApprovalRequestInput
    ) -> t.ApprovalRequestDTO: ...
    async def schedule_flag_change(
        self, input: t.ScheduleFlagChangeInput
    ) -> t.ScheduledChangeDTO: ...
    async def set_flag_enabled(self, input: t.SetFlagEnabledInput) -> t.FeatureFlagDTO: ...
    async def set_flag_rollout(self, input: t.SetFlagRolloutInput) -> t.FeatureFlagDTO: ...


@dataclass(frozen=True)
class Deps:
    launchdarkly: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            "https://app.launchdarkly.com/api/v2",
            auth=lambda: {"authorization": required(self.env, "LAUNCHDARKLY_ACCESS_TOKEN")},
            label="LaunchDarkly API",
        )

    async def create_flag(self, input: t.CreateFlagInput) -> t.FeatureFlagDTO:
        if not input["variations"]:
            raise ValueError("launchdarkly.createFlag requires at least one variation.")
        body = {
            "key": input["flagKey"],
            "name": input["name"],
            "variations": [pick(v, "value", "name", "description") for v in input["variations"]],
            **pick(input, "description", "temporary"),
        }
        return flag(
            await self.api.call("/flags/" + enc(input["projectKey"]), method="POST", body=body)
        )

    async def get_flag(self, input: t.GetFlagInput) -> t.FeatureFlagDTO:
        return flag(await self.api.call(flag_path(input)))

    async def _patch(
        self, input: Mapping[str, Any], instructions: list[dict[str, Any]], raw: Any
    ) -> t.FeatureFlagDTO:
        result = await self.api.call(
            flag_path(input),
            method="PATCH",
            body={"environmentKey": input["environmentKey"], "instructions": instructions},
            headers={"content-type": "application/json; domain-model=launchdarkly.semanticpatch"},
        )
        return flag(nullish(result, raw))

    async def set_flag_enabled(self, input: t.SetFlagEnabledInput) -> t.FeatureFlagDTO:
        raw = await self.api.call(flag_path(input))
        env = obj(obj(raw).get("environments")).get(input["environmentKey"])
        if isinstance(env, dict) and env.get("on") is input["enabled"]:
            return flag(raw)
        return await self._patch(
            input, [{"kind": "turnFlagOn" if input["enabled"] else "turnFlagOff"}], None
        )

    async def set_flag_rollout(self, input: t.SetFlagRolloutInput) -> t.FeatureFlagDTO:
        rollout = input["rollout"]
        if not rollout:
            raise ValueError("launchdarkly.setFlagRollout requires at least one rollout entry.")
        total: float = 0
        for entry in rollout:
            n = entry["weight"]
            if not numeric(n) or not math.isfinite(n) or int(n) != n or n < 0:
                raise ValueError(
                    "launchdarkly.setFlagRollout weights must be nonnegative integers."
                )
            total += n
        if total != 100000:
            raise ValueError(
                f"launchdarkly.setFlagRollout weights must total exactly "
                f"100000, got {js_string(total)}."
            )
        raw = await self.api.call(flag_path(input))
        return await self._patch(
            input,
            [{"kind": "updateFallthroughVariationOrRollout", "rolloutWeights": weights(rollout)}],
            raw,
        )

    async def add_flag_target(self, input: t.AddFlagTargetInput) -> t.FeatureFlagDTO:
        if not input["values"]:
            raise ValueError("launchdarkly.addFlagTarget requires at least one target value.")
        raw = await self.api.call(flag_path(input))
        return await self._patch(
            input,
            [{"kind": "addTargets", **pick(input, "variationId", "values", "contextKind")}],
            raw,
        )

    async def remove_flag_target(self, input: t.RemoveFlagTargetInput) -> t.FeatureFlagDTO:
        if not input["values"]:
            raise ValueError("launchdarkly.removeFlagTarget requires at least one target value.")
        raw = await self.api.call(flag_path(input))
        return await self._patch(
            input,
            [{"kind": "removeTargets", **pick(input, "variationId", "values", "contextKind")}],
            raw,
        )

    async def create_approval_request(
        self, input: t.CreateApprovalRequestInput
    ) -> t.ApprovalRequestDTO:
        if not input["instructions"]:
            raise ValueError(
                "launchdarkly.createApprovalRequest requires at least one instruction."
            )
        row = await self.api.call(
            env_path(input) + "/approval-requests",
            method="POST",
            headers=BETA,
            body={
                "description": input["description"],
                "instructions": [instruction(v) for v in input["instructions"]],
                **pick(input, "notifyMemberIds"),
            },
        )
        return approval(row)

    async def get_approval_request(self, input: t.GetApprovalRequestInput) -> t.ApprovalRequestDTO:
        return approval(
            await self.api.call(
                "/approval-requests/" + enc(input["approvalRequestId"]), headers=BETA
            )
        )

    async def review_approval_request(
        self, input: t.ReviewApprovalRequestInput
    ) -> t.ApprovalRequestDTO:
        if input["kind"] == "comment" and not input.get("comment", "").strip():
            raise ValueError(
                'launchdarkly.reviewApprovalRequest requires a comment when kind is "comment".'
            )
        return approval(
            await self.api.call(
                "/approval-requests/" + enc(input["approvalRequestId"]) + "/reviews",
                method="POST",
                headers=BETA,
                body=pick(input, "kind", "comment"),
            )
        )

    async def apply_approval_request(
        self, input: t.ApplyApprovalRequestInput
    ) -> t.ApplyApprovalRequestResult:
        raw = obj(
            await self.api.call(
                "/approval-requests/" + enc(input["approvalRequestId"]) + "/apply",
                method="POST",
                body={},
                headers=BETA,
            )
        )
        return {
            "approvalRequestId": input["approvalRequestId"],
            "status": approval_status(raw.get("status")),
        }

    async def await_approval(self, input: t.AwaitApprovalInput) -> t.AwaitApprovalResult:
        request = await self.get_approval_request(input)
        id = input["approvalRequestId"]
        if request["status"] == "failed":
            raise RuntimeError(f"LaunchDarkly approval request {id} failed to apply.")
        if request["reviewStatus"] == "approved":
            return {"approvalRequestId": id, "reviewStatus": "approved"}
        if request["reviewStatus"] == "declined":
            raise RuntimeError(f"LaunchDarkly approval request {id} was declined.")
        raise RuntimeError(f"LaunchDarkly approval request {id} is still pending.")

    async def schedule_flag_change(self, input: t.ScheduleFlagChangeInput) -> t.ScheduledChangeDTO:
        try:
            if not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
                input["executionDate"],
            ):
                raise ValueError()
            ms = (
                datetime.fromisoformat(input["executionDate"].replace("Z", "+00:00")).timestamp()
                * 1000
            )
        except ValueError:
            raise ValueError(
                f"launchdarkly.scheduleFlagChange requires an RFC 3339 "
                f"executionDate, got {input['executionDate']}."
            ) from None
        if not input["instructions"]:
            raise ValueError("launchdarkly.scheduleFlagChange requires at least one instruction.")
        row = obj(
            await self.api.call(
                env_path(input) + "/scheduled-changes",
                method="POST",
                headers=BETA,
                body={
                    "executionDate": int(ms),
                    "instructions": [instruction(v) for v in input["instructions"]],
                    **pick(input, "comment"),
                },
            )
        )
        return {
            "id": text(row.get("_id"), text(row.get("id"))),
            "executionDate": iso(row.get("executionDate")) or input["executionDate"],
            "instructions": input["instructions"],
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(launchdarkly=Client(http))


LaunchdarklyPort = Port
LaunchdarklyClient = Client
LaunchdarklyDeps = Deps
