"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import math
import os
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.http import ApiError, HttpClient, enc, nullish, pick, query, required

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def budget(value: Any, op: str) -> None:
    n = len(json_text(value).encode())
    if n >= 4194304:
        raise ValueError(
            f"{op} result is {n} bytes, at or above the 4194304-byte "
            f"task limit. Lower the limit or narrow the request."
        )


def number(value: Any, default: Any = None) -> Any:
    return (
        value
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
        else default
    )


def remap(input: Mapping[str, Any], names: Mapping[str, str]) -> dict[str, Any]:
    return {v: input[k] for k, v in names.items() if k in input}


def names(input: Mapping[str, Any], task: str, *keys: str) -> None:
    for key in keys:
        if not input[key].strip():
            raise ValueError(f"langsmith.{task} requires a non-blank {key}.")


def validate_rows(rows: Sequence[Mapping[str, Any]], task: str, plural: str, singular: str) -> None:
    if not 1 <= len(rows) <= 1000:
        raise ValueError(f"langsmith.{task} accepts 1 to 1000 {plural} per call.")
    seen: set[str] = set()
    for row in rows:
        id = row["id"]
        if not isinstance(id, str) or not id.strip():
            raise ValueError(
                f"langsmith.{task} requires a stable non-blank id on every {singular}."
            )
        if id in seen:
            raise ValueError(f'langsmith.{task} received a duplicate {singular} id "{id}".')
        seen.add(id)


def date_ms(value: str) -> float:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000
    except ValueError:
        return math.nan


def dataset(value: Any) -> t.DatasetDTO:
    row = obj(value)
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row.get("description"),
        "createdAt": row["created_at"],
    }


def example(row: Mapping[str, Any]) -> t.ExampleDTO:
    result: t.ExampleDTO = {
        "id": row["id"],
        "datasetId": row["dataset_id"],
        "inputs": obj(row.get("inputs")),
        "createdAt": row["created_at"],
    }
    if row.get("outputs") is not None:
        result["outputs"] = obj(row["outputs"])
    if row.get("metadata") is not None:
        result["metadata"] = obj(row["metadata"])
    return result


def experiment(value: Any) -> t.ExperimentDTO:
    row = obj(value)
    return {
        "id": row["id"],
        "name": row["name"],
        "referenceDatasetId": nullish(row.get("reference_dataset_id"), ""),
        "description": row.get("description"),
        "startTime": row["start_time"],
        "endTime": row.get("end_time"),
    }


class Port(Protocol):
    async def add_feedback(self, input: t.AddFeedbackInput) -> t.AddFeedbackResult: ...
    async def await_review(self, input: t.AwaitReviewInput) -> t.ReviewProgressDTO: ...
    async def close_experiment(self, input: t.CloseExperimentInput) -> t.CloseExperimentResult: ...
    async def create_comparison(self, input: t.CreateComparisonInput) -> t.ComparisonDTO: ...
    async def ensure_dataset(self, input: t.EnsureDatasetInput) -> t.DatasetDTO: ...
    async def ensure_experiment(self, input: t.EnsureExperimentInput) -> t.ExperimentDTO: ...
    async def gate_experiment(self, input: t.GateExperimentInput) -> t.GateExperimentResult: ...
    async def get_experiment_stats(
        self, input: t.GetExperimentStatsInput
    ) -> t.ExperimentStatsDTO: ...
    async def list_examples(self, input: t.ListExamplesInput) -> t.ListExamplesResult: ...
    async def log_experiment_runs(
        self, input: t.LogExperimentRunsInput
    ) -> t.LogExperimentRunsResult: ...
    async def start_review(self, input: t.StartReviewInput) -> t.StartReviewResult: ...
    async def upsert_examples(self, input: t.UpsertExamplesInput) -> t.UpsertExamplesResult: ...


@dataclass(frozen=True)
class Deps:
    langsmith: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.api = HttpClient(http, self._endpoint, auth=self._auth, label="LangSmith API")
        self.now: Callable[[], datetime] = lambda: datetime.now(UTC)

    def _endpoint(self) -> str:
        return self.env.get("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com").rstrip("/")

    def _auth(self) -> dict[str, str]:
        headers = {"x-api-key": required(self.env, "LANGSMITH_API_KEY")}
        if self.env.get("LANGSMITH_WORKSPACE_ID"):
            headers["x-tenant-id"] = self.env["LANGSMITH_WORKSPACE_ID"]
        return headers

    async def ensure_dataset(self, input: t.EnsureDatasetInput) -> t.DatasetDTO:
        names(input, "ensureDataset", "name")
        rows = array(
            await self.api.call(
                "/datasets?" + query({"limit": 1, "offset": 0, "name": input["name"]})
            )
        )
        if rows and rows[0].get("name") == input["name"]:
            return dataset(rows[0])
        return dataset(
            await self.api.call(
                "/datasets",
                method="POST",
                body={**pick(input, "name", "description"), "extra": {"source": "sdk"}},
            )
        )

    async def _examples(self, input: Mapping[str, Any], ids: list[str] | None = None) -> list[Any]:
        cap = int(input.get("limit", 1000))
        offset = int(input.get("offset", 0))
        rows: list[Any] = []
        while len(rows) < cap:
            size = min(100, cap - len(rows))
            params: dict[str, Any] = {
                "dataset": input["datasetId"],
                "inline_s3_urls": True,
                "limit": size,
                "offset": offset,
            }
            if "metadata" in input:
                params["metadata"] = json_text(input["metadata"])
            path = "/examples?" + query(params)
            if ids:
                path += "".join("&id=" + enc(id) for id in ids)
            page = array(await self.api.call(path))
            rows.extend(page[:size])
            offset += len(page)
            if len(page) < size:
                break
        return rows

    async def _write_examples(
        self, dataset_id: str, examples: list[t.UpsertExampleDTO], method: str
    ) -> None:
        files: list[tuple[str, tuple[str, bytes, str]]] = []
        for example in examples:
            id = example["id"]
            files.append(
                (id, ("blob", json_text(pick(example, "metadata")).encode(), "application/json"))
            )
            for key in ("inputs", "outputs"):
                if key in example:
                    files.append(
                        (
                            id + "." + key,
                            ("blob", json_text(example[key]).encode(), "application/json"),
                        )
                    )
        prefix = "/platform/" if self._endpoint().endswith("/v1") else "/v1/platform/"
        response = await self.http.request(
            method,
            self._endpoint() + prefix + "datasets/" + enc(dataset_id) + "/examples",
            headers=self._auth(),
            files=files,
        )
        if not response.is_success:
            raise ApiError(
                response.status_code,
                f"LangSmith API examples: HTTP {response.status_code}: {response.text}",
            )

    async def upsert_examples(self, input: t.UpsertExamplesInput) -> t.UpsertExamplesResult:
        validate_rows(input["examples"], "upsertExamples", "examples", "example")
        ids = [e["id"] for e in input["examples"]]
        existing = {
            e["id"]
            for e in await self._examples({"datasetId": input["datasetId"], "limit": len(ids)}, ids)
        }
        creates = [e for e in input["examples"] if e["id"] not in existing]
        updates = [e for e in input["examples"] if e["id"] in existing]
        if creates:
            await self._write_examples(input["datasetId"], creates, "POST")
        if updates:
            await self._write_examples(input["datasetId"], updates, "PATCH")
        return {"exampleIds": ids}

    async def list_examples(self, input: t.ListExamplesInput) -> t.ListExamplesResult:
        if "limit" in input and not 1 <= input["limit"] <= 1000:
            raise ValueError("langsmith.listExamples limit must be between 1 and 1000.")
        rows = await self._examples(input)
        limit = input.get("limit", 1000)
        result: t.ListExamplesResult = {
            "examples": [example(r) for r in rows],
            "nextOffset": input.get("offset", 0) + limit if len(rows) >= limit else None,
        }
        budget(result, "langsmith.listExamples")
        return result

    async def ensure_experiment(self, input: t.EnsureExperimentInput) -> t.ExperimentDTO:
        names(input, "ensureExperiment", "name", "referenceDatasetId")
        rows = array(
            await self.api.call(
                "/sessions?" + query({"name": input["name"], "limit": 1, "offset": 0})
            )
        )
        if rows and rows[0].get("name") == input["name"]:
            ref = nullish(rows[0].get("reference_dataset_id"), "")
            if ref != input["referenceDatasetId"]:
                raise ValueError(
                    f'LangSmith experiment "{input["name"]}" already exists '
                    f'with reference dataset "{ref}", not the requested '
                    f'"{input["referenceDatasetId"]}".'
                )
            return experiment(rows[0])
        body = {
            "name": input["name"],
            "description": input.get("description"),
            "reference_dataset_id": input["referenceDatasetId"],
            "extra": {"metadata": input["metadata"]} if "metadata" in input else {},
        }
        return experiment(await self.api.call("/sessions", method="POST", body=body))

    async def log_experiment_runs(
        self, input: t.LogExperimentRunsInput
    ) -> t.LogExperimentRunsResult:
        validate_rows(input["runs"], "logExperimentRuns", "runs", "run")
        runs = []
        for run in input["runs"]:
            if not isinstance(run["traceId"], str) or not run["traceId"].strip():
                raise ValueError(
                    "langsmith.logExperimentRuns requires a stable non-blank traceId on every run."
                )
            if date_ms(run["endTime"]) < date_ms(run["startTime"]):
                raise ValueError(
                    f'langsmith.logExperimentRuns run "{run["id"]}" has endTime before startTime.'
                )
            body = {
                "session_id": input["experimentId"],
                **remap(
                    run,
                    {
                        "id": "id",
                        "traceId": "trace_id",
                        "name": "name",
                        "runType": "run_type",
                        "inputs": "inputs",
                        "outputs": "outputs",
                        "error": "error",
                        "startTime": "start_time",
                        "endTime": "end_time",
                        "referenceExampleId": "reference_example_id",
                    },
                ),
            }
            if "metadata" in run:
                body["extra"] = {"metadata": run["metadata"]}
            runs.append(body)
        await self.api.call("/api/v1/runs/batch", method="POST", body={"post": runs})
        return {"runIds": [r["id"] for r in input["runs"]]}

    async def close_experiment(self, input: t.CloseExperimentInput) -> t.CloseExperimentResult:
        names(input, "closeExperiment", "experimentId")
        end = (
            input.get("endTime")
            if "endTime" in input
            else self.now().isoformat(timespec="milliseconds").replace("+00:00", "Z")
        )
        await self.api.call(
            "/api/v1/sessions/" + enc(input["experimentId"]), method="PATCH", body={"end_time": end}
        )
        return {"experimentId": input["experimentId"], "endTime": cast(str, end), "closed": True}

    async def _stats(self, id: str) -> t.ExperimentStatsDTO:
        row = obj(await self.api.call("/sessions/" + enc(id) + "?include_stats=true"))
        return {
            "experimentId": id,
            "runCount": number(row.get("run_count"), 0),
            "errorRate": number(row.get("error_rate"), 0),
            "latencyP50": number(row.get("latency_p50")),
            "latencyP99": number(row.get("latency_p99")),
            "totalTokens": number(row.get("total_tokens")),
            "totalCost": number(row.get("total_cost")),
            "feedback": {
                k: {
                    "key": k,
                    "count": number(obj(v).get("n"), 0),
                    "mean": number(obj(v).get("avg")),
                }
                for k, v in obj(row.get("feedback_stats")).items()
            },
        }

    async def get_experiment_stats(self, input: t.GetExperimentStatsInput) -> t.ExperimentStatsDTO:
        names(input, "getExperimentStats", "experimentId")
        return await self._stats(input["experimentId"])

    async def add_feedback(self, input: t.AddFeedbackInput) -> t.AddFeedbackResult:
        names(input, "addFeedback", "feedbackId", "runId", "key")
        if "score" not in input and "value" not in input:
            raise ValueError("langsmith.addFeedback requires a score or a value.")
        if "score" in input and not 0 <= input["score"] <= 1:
            raise ValueError("langsmith.addFeedback score must be in [0, 1].")
        await self.api.call(
            "/feedback",
            method="POST",
            body={
                "id": input["feedbackId"],
                "run_id": input["runId"],
                "feedback_source": {"type": "api", "metadata": {}},
                **pick(input, "key", "score", "value", "comment"),
            },
        )
        return {"feedbackId": input["feedbackId"], "runId": input["runId"], "applied": True}

    async def create_comparison(self, input: t.CreateComparisonInput) -> t.ComparisonDTO:
        names(input, "createComparison", "comparisonId", "referenceDatasetId")
        if len(set(input["experimentIds"])) < 2:
            raise ValueError(
                "langsmith.createComparison requires at least two unique experiment IDs."
            )
        body = {
            "id": input["comparisonId"],
            "name": input["name"],
            "experiment_ids": input["experimentIds"],
            "reference_dataset_id": input["referenceDatasetId"],
            **pick(input, "description"),
        }
        if "metadata" in input:
            body["extra"] = {"metadata": input["metadata"]}
        raw = obj(await self.api.call("/api/v1/datasets/comparative", method="POST", body=body))
        return {
            "id": raw["id"] if isinstance(raw.get("id"), str) else input["comparisonId"],
            "name": raw["name"] if isinstance(raw.get("name"), str) else input["name"],
            "experimentIds": input["experimentIds"],
            "referenceDatasetId": input["referenceDatasetId"],
            "createdAt": raw["created_at"] if isinstance(raw.get("created_at"), str) else "",
        }

    async def start_review(self, input: t.StartReviewInput) -> t.StartReviewResult:
        names(input, "startReview", "queueName")
        if not input["feedbackKeys"]:
            raise ValueError("langsmith.startReview requires at least one feedback key.")
        if any(not isinstance(k, str) or not k.strip() for k in input["feedbackKeys"]):
            raise ValueError("langsmith.startReview requires non-blank feedback keys.")
        if not 1 <= len(input["runIds"]) <= 1000:
            raise ValueError("langsmith.startReview accepts 1 to 1000 run IDs per call.")
        if any(not isinstance(k, str) or not k.strip() for k in input["runIds"]):
            raise ValueError("langsmith.startReview requires non-blank run IDs.")
        ids = list(dict.fromkeys(input["runIds"]))
        raw = await self.api.call("/api/v1/annotation-queues?name=" + enc(input["queueName"]))
        rows = raw if isinstance(raw, list) else array(obj(raw).get("queues"))
        match = next(
            (
                r
                for r in rows
                if r.get("name") == input["queueName"] and isinstance(r.get("id"), str)
            ),
            None,
        )
        if match is None:
            match = obj(
                await self.api.call(
                    "/api/v1/annotation-queues",
                    method="POST",
                    body={
                        "name": input["queueName"],
                        **pick(input, "description"),
                        **remap(input, {"rubricInstructions": "rubric_instructions"}),
                    },
                )
            )
        id = match["id"] if isinstance(match.get("id"), str) else ""
        try:
            await self.api.call(
                "/api/v1/annotation-queues/" + enc(id) + "/runs",
                method="POST",
                body=ids,
                response_type="text",
            )
        except ApiError as error:
            if error.status != 409:
                raise
        return {"queueId": id, "runIds": ids, "feedbackKeys": input["feedbackKeys"]}

    async def await_review(self, input: t.AwaitReviewInput) -> t.ReviewProgressDTO:
        raw = await self.api.call(
            "/api/v1/feedback?" + "&".join("run=" + enc(id) for id in input["runIds"])
        )
        rows = raw if isinstance(raw, list) else array(obj(raw).get("feedback"))
        keys: dict[str, set[str]] = {}
        for row in rows:
            if isinstance(row.get("run_id"), str) and isinstance(row.get("key"), str):
                keys.setdefault(row["run_id"], set()).add(row["key"])
        reviewed = [
            id
            for id in input["runIds"]
            if all(k in keys.get(id, set()) for k in input["feedbackKeys"])
        ]
        pending = [id for id in input["runIds"] if id not in reviewed]
        if pending:
            raise RuntimeError(
                f'LangSmith review of queue "{input["queueId"]}" is still '
                f"pending: not every run has all required feedback keys."
            )
        return {
            "queueId": input["queueId"],
            "reviewedRunIds": reviewed,
            "pendingRunIds": pending,
            "complete": True,
        }

    async def gate_experiment(self, input: t.GateExperimentInput) -> t.GateExperimentResult:
        thresholds = input["thresholds"]
        if "minimumReviewed" in thresholds and "minimumScores" not in thresholds:
            raise ValueError(
                "langsmith.gateExperiment requires "
                "thresholds.minimumScores when "
                "thresholds.minimumReviewed is set: the reviewed count "
                "is derived from the requested feedback keys."
            )
        stats = await self._stats(input["experimentId"])
        violations: list[t.GateViolation] = []
        for key, minimum in thresholds.get("minimumScores", {}).items():
            actual = obj(stats["feedback"].get(key)).get("mean")
            if actual is None or actual < minimum:
                violations.append(
                    {"metric": key, "actual": actual, "operator": ">=", "threshold": minimum}
                )
        if "maximumErrorRate" in thresholds and stats["errorRate"] > thresholds["maximumErrorRate"]:
            violations.append(
                {
                    "metric": "error_rate",
                    "actual": stats["errorRate"],
                    "operator": "<=",
                    "threshold": thresholds["maximumErrorRate"],
                }
            )
        if "minimumReviewed" in thresholds:
            reviewed = min(
                (
                    obj(stats["feedback"].get(key)).get("count", 0)
                    for key in thresholds.get("minimumScores", {})
                ),
                default=0,
            )
            if reviewed < thresholds["minimumReviewed"]:
                violations.append(
                    {
                        "metric": "reviewed",
                        "actual": reviewed,
                        "operator": ">=",
                        "threshold": thresholds["minimumReviewed"],
                    }
                )
        if violations:
            raise ValueError("Release gate failed: " + json_text(violations))
        return {"passed": True, "stats": stats}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(langsmith=Client(http))


LangsmithPort = Port
LangsmithClient = Client
LangsmithDeps = Deps
