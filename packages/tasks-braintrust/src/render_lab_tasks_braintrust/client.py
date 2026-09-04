"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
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


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def number(value: Any, default: Any = None) -> Any:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def budget(label: str, value: Any) -> None:
    size = len(json_text(value).encode())
    if size >= 4 * 1024 * 1024:
        raise ValueError(
            f"Braintrust {label} result is {size} bytes, at or above "
            f"the 4194304 byte limit. Lower the limit or narrow the "
            f"request."
        )


def validate_names(input: Mapping[str, Any], task: str, *keys: str) -> None:
    for key in keys:
        if not input[key].strip():
            raise ValueError(f"braintrust.{task} requires a non-blank {key}.")


def validate_rows(rows: Sequence[Mapping[str, Any]], task: str) -> None:
    if not 1 <= len(rows) <= 1000:
        raise ValueError(f"braintrust.{task} accepts 1 to 1000 rows per call.")
    seen: set[str] = set()
    for row in rows:
        id = row["id"]
        if not isinstance(id, str) or not id.strip():
            raise ValueError(f"braintrust.{task} requires a stable non-blank id on every row.")
        if id in seen:
            raise ValueError(f'braintrust.{task} received a duplicate row id "{id}".')
        seen.add(id)


def dataset(value: Any) -> t.DatasetDTO:
    row = obj(value)
    return {
        "id": nullish(row.get("id"), ""),
        "projectId": nullish(row.get("project_id"), ""),
        "name": nullish(row.get("name"), ""),
        "description": row.get("description"),
    }


def dataset_row(value: Any) -> t.DatasetRowDTO:
    row = obj(value)
    result = {
        "id": nullish(row.get("id"), ""),
        "input": row.get("input"),
        **pick(row, "expected", "metadata"),
    }
    if isinstance(row.get("tags"), list):
        result["tags"] = row["tags"]
    return cast(t.DatasetRowDTO, result)


def function_ref(ref: Mapping[str, Any]) -> dict[str, Any]:
    return {"function_id": ref["functionId"], **pick(ref, "version")}


def summary(value: Any) -> t.ExperimentSummaryDTO:
    row = obj(value)
    return {
        "projectName": nullish(row.get("project_name"), ""),
        "experimentName": nullish(row.get("experiment_name"), ""),
        "experimentId": nullish(row.get("experiment_id"), ""),
        "experimentUrl": nullish(row.get("experiment_url"), ""),
        "comparisonExperimentName": row.get("comparison_experiment_name"),
        "scores": {
            k: {
                "score": number(obj(v).get("score")),
                "diff": number(obj(v).get("diff")),
                "improvements": number(obj(v).get("improvements"), 0),
                "regressions": number(obj(v).get("regressions"), 0),
            }
            for k, v in obj(row.get("scores")).items()
        },
        "metrics": {
            k: {
                "metric": number(obj(v).get("metric")),
                "unit": obj(v).get("unit") if isinstance(obj(v).get("unit"), str) else None,
            }
            for k, v in obj(row.get("metrics")).items()
        },
    }


def build_review_query(input: Mapping[str, Any]) -> str:
    key = '"' + input["scoreKey"].replace('"', '""') + '"'
    experiment = "'" + input["experimentId"].replace("'", "''") + "'"
    return (
        f"\nSELECT\n  sum(CASE WHEN scores.{key} IS NOT NULL THEN "
        f"1 ELSE 0 END) AS reviewed,\n  sum(CASE WHEN is_root "
        f"THEN 1 ELSE 0 END) AS total\nFROM "
        f"experiment({experiment})\n"
    )


class Port(Protocol):
    async def add_feedback(self, input: t.AddFeedbackInput) -> t.AddFeedbackResult: ...
    async def await_review(self, input: t.AwaitReviewInput) -> t.ReviewProgressDTO: ...
    async def delete_dataset_rows(
        self, input: t.DeleteDatasetRowsInput
    ) -> t.DeleteDatasetRowsResult: ...
    async def ensure_dataset(self, input: t.EnsureDatasetInput) -> t.DatasetDTO: ...
    async def ensure_experiment(self, input: t.EnsureExperimentInput) -> t.ExperimentDTO: ...
    async def gate_experiment(self, input: t.GateExperimentInput) -> t.GateExperimentResult: ...
    async def get_review_progress(self, input: t.GetReviewProgressInput) -> t.ReviewProgressDTO: ...
    async def list_dataset_rows(self, input: t.ListDatasetRowsInput) -> t.ListDatasetRowsResult: ...
    async def log_experiment_results(
        self, input: t.LogExperimentResultsInput
    ) -> t.LogExperimentResultsResult: ...
    async def run_eval(self, input: t.RunEvalInput) -> t.ExperimentSummaryDTO: ...
    async def summarize_experiment(
        self, input: t.SummarizeExperimentInput
    ) -> t.ExperimentSummaryDTO: ...
    async def upsert_dataset_rows(
        self, input: t.UpsertDatasetRowsInput
    ) -> t.UpsertDatasetRowsResult: ...


@dataclass(frozen=True)
class Deps:
    braintrust: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            lambda: self.env.get("BRAINTRUST_API_URL", "https://api.braintrust.dev"),
            auth=lambda: {"authorization": "Bearer " + required(self.env, "BRAINTRUST_API_KEY")},
            label="Braintrust API",
        )

    async def ensure_dataset(self, input: t.EnsureDatasetInput) -> t.DatasetDTO:
        validate_names(input, "ensureDataset", "projectId", "name")
        rows = array(
            obj(
                await self.api.call(
                    "/v1/dataset?project_id="
                    + enc(input["projectId"])
                    + "&dataset_name="
                    + enc(input["name"])
                )
            ).get("objects")
        )
        row = (
            rows[0]
            if rows
            else await self.api.call(
                "/v1/dataset",
                method="POST",
                body={"project_id": input["projectId"], **pick(input, "name", "description")},
            )
        )
        return dataset(row)

    async def ensure_experiment(self, input: t.EnsureExperimentInput) -> t.ExperimentDTO:
        validate_names(input, "ensureExperiment", "projectId", "name")
        rows = array(
            obj(
                await self.api.call(
                    "/v1/experiment?project_id="
                    + enc(input["projectId"])
                    + "&experiment_name="
                    + enc(input["name"])
                )
            ).get("objects")
        )
        body = {"project_id": input["projectId"], **pick(input, "name", "description")}
        if "baseExperimentId" in input:
            body["base_exp_id"] = input["baseExperimentId"]
        row = obj(
            rows[0] if rows else await self.api.call("/v1/experiment", method="POST", body=body)
        )
        result: t.ExperimentDTO = {**dataset(row), "baseExperimentId": row.get("base_exp_id")}
        if "baseExperimentId" in input and result["baseExperimentId"] != input["baseExperimentId"]:
            raise ValueError(
                f"braintrust.ensureExperiment: experiment "
                f'"{input["name"]}" already exists with base '
                f"{json_text(result['baseExperimentId'])}, which "
                f"conflicts with the requested base "
                f"{json_text(input['baseExperimentId'])}."
            )
        return result

    async def upsert_dataset_rows(
        self, input: t.UpsertDatasetRowsInput
    ) -> t.UpsertDatasetRowsResult:
        validate_rows(input["rows"], "upsertDatasetRows")
        events = [pick(row, "id", "input", "expected", "metadata", "tags") for row in input["rows"]]
        data = obj(
            await self.api.call(
                "/v1/dataset/" + enc(input["datasetId"]) + "/insert",
                method="POST",
                body={"events": events},
            )
        )
        return {
            "rowIds": data["row_ids"]
            if isinstance(data.get("row_ids"), list)
            else [r["id"] for r in input["rows"]]
        }

    async def list_dataset_rows(self, input: t.ListDatasetRowsInput) -> t.ListDatasetRowsResult:
        if "limit" in input and not 1 <= input["limit"] <= 1000:
            raise ValueError("braintrust.listDatasetRows limit must be between 1 and 1000.")
        data = obj(
            await self.api.call(
                "/v1/dataset/" + enc(input["datasetId"]) + "/fetch",
                method="POST",
                body=pick(input, "limit", "cursor"),
            )
        )
        result: t.ListDatasetRowsResult = {
            "rows": [dataset_row(r) for r in array(data.get("events"))],
            "nextCursor": data.get("cursor"),
        }
        budget("listDatasetRows", result)
        return result

    async def delete_dataset_rows(
        self, input: t.DeleteDatasetRowsInput
    ) -> t.DeleteDatasetRowsResult:
        ids = input["rowIds"]
        if not ids:
            return {"deletedRowIds": []}
        if len(ids) > 1000:
            raise ValueError("braintrust.deleteDatasetRows accepts at most 1000 ids per call.")
        if any(not isinstance(id, str) or not id.strip() for id in ids):
            raise ValueError("braintrust.deleteDatasetRows requires non-blank row ids.")
        await self.api.call(
            "/v1/dataset/" + enc(input["datasetId"]) + "/insert",
            method="POST",
            body={"events": [{"id": id, "_object_delete": True} for id in ids]},
        )
        return {"deletedRowIds": ids}

    async def run_eval(self, input: t.RunEvalInput) -> t.ExperimentSummaryDTO:
        if not input["scores"]:
            raise ValueError("braintrust.runEval requires at least one scoring function reference.")
        body: dict[str, Any] = {
            "project_id": input["projectId"],
            "data": {"dataset_id": input["datasetId"]},
            "task": function_ref(input["task"]),
            "scores": [function_ref(r) for r in input["scores"]],
            "stream": False,
            **pick(input, "metadata"),
        }
        if "experimentName" in input:
            body["experiment_name"] = input["experimentName"]
        if "repoCommit" in input:
            body["repo_info"] = {"commit": input["repoCommit"]}
        data = obj(await self.api.call("/v1/eval", method="POST", body=body))
        result = summary(nullish(data.get("summary"), data))
        budget("runEval", result)
        return result

    async def log_experiment_results(
        self, input: t.LogExperimentResultsInput
    ) -> t.LogExperimentResultsResult:
        validate_rows(input["rows"], "logExperimentResults")
        for row in input["rows"]:
            for key, value in row.get("scores", {}).items():
                if value < 0 or value > 1:
                    raise ValueError(
                        f'braintrust.logExperimentResults score "{key}" on row '
                        f'"{row["id"]}" is {js_string(value)}; scores must be '
                        f"within [0, 1]."
                    )
        data = obj(
            await self.api.call(
                "/v1/experiment/" + enc(input["experimentId"]) + "/insert",
                method="POST",
                body={
                    "events": [
                        pick(
                            r,
                            "id",
                            "input",
                            "output",
                            "expected",
                            "scores",
                            "metrics",
                            "metadata",
                            "tags",
                        )
                        for r in input["rows"]
                    ]
                },
            )
        )
        return {
            "rowIds": data["row_ids"]
            if isinstance(data.get("row_ids"), list)
            else [r["id"] for r in input["rows"]]
        }

    async def _summary(self, input: Mapping[str, Any]) -> t.ExperimentSummaryDTO:
        path = "/v1/experiment/" + enc(input["experimentId"]) + "/summarize?summarize_scores=true"
        if "comparisonExperimentId" in input:
            path += "&comparison_experiment_id=" + enc(input["comparisonExperimentId"])
        result = summary(await self.api.call(path))
        budget("summarizeExperiment", result)
        return result

    async def summarize_experiment(
        self, input: t.SummarizeExperimentInput
    ) -> t.ExperimentSummaryDTO:
        validate_names(input, "summarizeExperiment", "experimentId")
        return await self._summary(input)

    async def add_feedback(self, input: t.AddFeedbackInput) -> t.AddFeedbackResult:
        if not input.get("scores") and not input.get("comment"):
            raise ValueError("braintrust.addFeedback requires at least one score or a comment.")
        await self.api.call(
            "/v1/experiment/" + enc(input["experimentId"]) + "/feedback",
            method="POST",
            body={
                "feedback": [{"id": input["rowId"], **pick(input, "scores", "comment", "source")}]
            },
        )
        return {"experimentId": input["experimentId"], "rowId": input["rowId"], "applied": True}

    async def _review(self, input: Mapping[str, Any]) -> t.ReviewProgressDTO:
        rows = obj(
            await self.api.call(
                "/btql", method="POST", body={"query": build_review_query(input), "fmt": "json"}
            )
        ).get("data")
        row = obj(rows[0]) if isinstance(rows, list) and rows else {}
        reviewed = number(row.get("reviewed"), 0)
        total = number(row.get("total"), 0)
        return {
            "experimentId": input["experimentId"],
            "scoreKey": input["scoreKey"],
            "reviewed": reviewed,
            "total": total,
            "pending": max(0, total - reviewed),
            "complete": total > 0 and reviewed >= total,
        }

    async def get_review_progress(self, input: t.GetReviewProgressInput) -> t.ReviewProgressDTO:
        validate_names(input, "getReviewProgress", "experimentId", "scoreKey")
        return await self._review(input)

    async def await_review(self, input: t.AwaitReviewInput) -> t.ReviewProgressDTO:
        result = await self._review(input)
        if result["complete"] and (
            "minimumReviewed" not in input or result["reviewed"] >= input["minimumReviewed"]
        ):
            return result
        raise RuntimeError(
            f"Braintrust review of experiment "
            f'"{input["experimentId"]}" for score '
            f'"{input["scoreKey"]}" is still pending.'
        )

    async def gate_experiment(self, input: t.GateExperimentInput) -> t.GateExperimentResult:
        thresholds = input["thresholds"]
        if "minimumReviewed" in thresholds and "reviewScoreKey" not in input:
            raise ValueError(
                "braintrust.gateExperiment requires reviewScoreKey when "
                "thresholds.minimumReviewed is set."
            )
        result = await self._summary(input)
        violations: list[t.GateViolation] = []
        for key, minimum in thresholds.get("minimumScores", {}).items():
            actual = obj(result["scores"].get(key)).get("score")
            if actual is None or actual < minimum:
                violations.append(
                    {"metric": key, "actual": actual, "operator": ">=", "threshold": minimum}
                )
        if "maximumErrorRate" in thresholds:
            actual = obj(result["metrics"].get("error_rate")).get("metric")
            if actual is None or actual > thresholds["maximumErrorRate"]:
                violations.append(
                    {
                        "metric": "error_rate",
                        "actual": actual,
                        "operator": "<=",
                        "threshold": thresholds["maximumErrorRate"],
                    }
                )
        if "minimumReviewed" in thresholds:
            progress = await self._review(
                {"experimentId": input["experimentId"], "scoreKey": input["reviewScoreKey"]}
            )
            if progress["reviewed"] < thresholds["minimumReviewed"]:
                violations.append(
                    {
                        "metric": "reviewed",
                        "actual": progress["reviewed"],
                        "operator": ">=",
                        "threshold": thresholds["minimumReviewed"],
                    }
                )
        if violations:
            raise ValueError("Release gate failed: " + json_text(violations))
        return {"passed": True, "summary": result}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(braintrust=Client(http))


BraintrustPort = Port
BraintrustClient = Client
BraintrustDeps = Deps
