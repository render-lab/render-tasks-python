"""Generate Python coverage notices from parity.json and validate named warnings."""

import argparse
import json
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://render-tasks-website.onrender.com"
START = "<!-- verification:start -->"
END = "<!-- verification:end -->"
LEVELS = ("Hosted verified", "Partially verified", "Unit tested")
SUPPORT = {"tasks-core", "test-utils", "triggers", "media-contract"}


class WarningGroup(TypedDict):
    tasks: list[str]
    text: str


class Notice(TypedDict, total=False):
    warnings: list[WarningGroup]
    note: str


def block(lines: list[str]) -> str:
    return "\n".join([START, *lines, END])


def generated() -> dict[Path, str]:
    parity = json.loads((ROOT / "parity.json").read_text())
    notices: dict[str, Notice] = json.loads((ROOT / "docs/operation-warnings.json").read_text())
    groups: dict[str, list[str]] = {level: [] for level in LEVELS}
    updates: dict[Path, str] = {}
    for package in parity["packages"]:
        folder = package["pythonDistribution"].removeprefix("render-lab-")
        path = ROOT / "packages" / folder / "README.md"
        names = set(package["tasks"])
        if folder in SUPPORT:
            if names:
                raise ValueError(f"Unexpected tasks in {folder}")
            updates[path] = block(
                [
                    "> **Experimental · Supporting package**",
                    "> This library registers no tasks. Pin a version. APIs can change.",
                    f"> [How task packs are tested]({SITE}/status/#verification)",
                ]
            )
            continue
        slug = folder.removeprefix("tasks-")
        notice = notices.pop(slug)
        if not names:
            raise ValueError(f"No tasks for {slug}")
        live: set[str] = set()
        hosted: set[str] = set()
        dates: list[str] = []
        for check in parity["verification"]["checks"]:
            matches = names.intersection(check["tasks"])
            if matches and check["kind"] in {"live", "hosted-live"}:
                live.update(matches)
                dates.append(check["recordedAt"])
                if check["kind"] == "hosted-live":
                    hosted.update(matches)
        level = LEVELS[0] if hosted == names else LEVELS[1] if live else LEVELS[2]
        groups[level].append(f"[{slug}](packages/{folder}/README.md)")
        summary = (
            f"{len(live)}/{len(names)} operations passed live checks, "
            f"{len(hosted)} on Render. Latest {max(dates)}. Results may predate this release."
            if live
            else f"No live checks recorded for these {len(names)} operations. "
            "Unit tests use simulated dependencies."
        )
        lines = [f"> **Experimental · {level} · Python**", f"> {summary}"]
        if "note" in notice:
            lines.append(f"> {notice['note']}")
        lines.extend(
            [
                f"> Pin an exact version. [See results]({SITE}/tasks/{slug}/#verification)",
                "",
                "**Before running these operations**",
                "",
            ]
        )
        seen: set[str] = set()
        for warning in notice["warnings"]:
            tasks = warning["tasks"]
            if not tasks or not warning["text"].strip():
                raise ValueError(f"Empty warning in {slug}")
            for name in tasks:
                if name not in names or name in seen:
                    raise ValueError(f"Invalid warning target {name} in {slug}")
                seen.add(name)
            refs = ", ".join(f"`{name}`" for name in tasks)
            lines.append(f"- {refs} — {warning['text']}")
        updates[path] = block(lines)
    if notices or set(updates) != set(ROOT.glob("packages/*/README.md")):
        raise ValueError("Check parity packages, README paths and warning inventory")
    rows = [
        "## Python verification",
        "",
        "Hosted verified means every operation passed on Render with a real service. "
        "Partially verified means some live checks passed. Unit tested means no live check "
        "is recorded. Results may come from earlier versions.",
        "",
        "| Coverage | Packs |",
        "| --- | --- |",
        *[
            f"| {level} ({len(links)}) | {', '.join(sorted(links))} |"
            for level, links in groups.items()
        ],
        "",
        f"[Compare both languages and review connection limits]({SITE}/status/#verification)",
    ]
    updates[ROOT / "README.md"] = block(rows)
    return updates


def update(*, write: bool) -> list[str]:
    stale = []
    for path, content in generated().items():
        original = path.read_text()
        before, _, rest = original.partition(START)
        _, _, after = rest.partition(END)
        if original.count(START) != 1 or original.count(END) != 1 or END not in rest:
            raise ValueError(f"Expected one verification block in {path}")
        updated = before + content + after
        if original != updated:
            stale.append(str(path.relative_to(ROOT)))
            if write:
                path.write_text(updated)
    return stale


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    changes = update(write=not args.check)
    if changes and args.check:
        raise SystemExit(f"Run python scripts/verification_readmes.py to refresh {changes}")
