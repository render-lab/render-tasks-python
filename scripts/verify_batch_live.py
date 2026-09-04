"""Opt-in, read-only vendor checks. Never print credentials or vendor records."""

from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class Check:
    operation: str
    credentials: tuple[str, ...]
    fields: tuple[tuple[str, str], ...] = ()
    defaults: tuple[tuple[str, Any], ...] = ()


CHECKS = {
    "cloudflare": Check("list_dns_records", ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE_ID")),
    "discord": Check(
        "list_messages",
        ("DISCORD_BOT_TOKEN",),
        (("channelId", "TASKPACK_DISCORD_CHANNEL"),),
        (("limit", 1),),
    ),
    "figma": Check("get_file", ("FIGMA_TOKEN",), (("fileKey", "TASKPACK_FIGMA_FILE"),)),
    "gitlab": Check(
        "list_merge_requests",
        ("GITLAB_TOKEN",),
        (("project", "TASKPACK_GITLAB_PROJECT"),),
        (("limit", 1),),
    ),
    "hubspot": Check("search_contacts", ("HUBSPOT_ACCESS_TOKEN",), defaults=(("limit", 1),)),
    "intercom": Check(
        "get_contact", ("INTERCOM_ACCESS_TOKEN",), (("contactId", "TASKPACK_INTERCOM_CONTACT"),)
    ),
    "jira": Check(
        "jql",
        ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN"),
        (("jql", "TASKPACK_JIRA_JQL"),),
        (("limit", 1),),
    ),
    "linear": Check("list_teams", ("LINEAR_API_KEY",), defaults=(("limit", 1),)),
    "pagerduty": Check("list_on_call", ("PAGERDUTY_API_TOKEN",), defaults=(("limit", 1),)),
    "sentry": Check("list_projects", ("SENTRY_AUTH_TOKEN", "SENTRY_ORG")),
}


def prepare(pack: str, env: Mapping[str, str]) -> tuple[dict[str, Any], list[str]]:
    check = CHECKS[pack]
    required = (*check.credentials, *(variable for _, variable in check.fields))
    missing = [variable for variable in required if not env.get(variable)]
    data = dict(check.defaults)
    data.update({field: env[variable] for field, variable in check.fields if env.get(variable)})
    return data, missing


async def verify(pack: str, *, run: bool, env: Mapping[str, str]) -> dict[str, Any]:
    data, missing = prepare(pack, env)
    result: dict[str, Any] = {"pack": pack, "operation": CHECKS[pack].operation}
    if missing:
        return result | {"status": "blocked", "missing": missing}
    if not run:
        return result | {"status": "configured-not-run"}
    module = importlib.import_module(f"render_lab_tasks_{pack}.tasks")
    impl = getattr(module, CHECKS[pack].operation + "_impl")
    try:
        # These leaf implementations never dispatch children; hosted durability is a separate check.
        output = await impl(None, data)
        json.dumps(output, allow_nan=False)
    except Exception as error:
        # API errors can contain contact data or credentials echoed by a server.
        return result | {
            "status": "failed",
            "errorType": type(error).__name__,
            "httpStatus": getattr(error, "status", None),
        }
    return result | {
        "status": "passed",
        "resultType": type(output).__name__,
        "count": len(output) if isinstance(output, list) else None,
    }


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", choices=["all", *CHECKS], default="all")
    parser.add_argument("--run", action="store_true", help="Make real, read-only API calls")
    args = parser.parse_args()
    selected = CHECKS if args.pack == "all" else [args.pack]
    results = [await verify(pack, run=args.run, env=os.environ) for pack in selected]
    print(json.dumps({"checkedAt": datetime.now(UTC).isoformat(), "results": results}, indent=2))
    return 0 if all(row["status"] in ("passed", "configured-not-run") for row in results) else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
