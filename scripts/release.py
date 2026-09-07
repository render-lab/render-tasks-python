"""Plan dependency-ordered releases and select exact checked artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import tomllib
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[1]


class Package(TypedDict):
    name: str
    version: str
    environment: str
    tier: int


def inventory(root: Path = ROOT) -> list[Package]:
    projects = {
        project["name"]: project
        for path in sorted((root / "packages").glob("*/pyproject.toml"))
        for project in [tomllib.loads(path.read_text())["project"]]
    }
    levels: dict[str, int] = {}

    def level(name: str, visiting: frozenset[str] = frozenset()) -> int:
        if name in visiting:
            raise ValueError(f"Circular workspace dependency: {name}")
        if name not in levels:
            deps = [re.split(r"[<>=!~;\[ ]", d)[0] for d in projects[name].get("dependencies", [])]
            levels[name] = max(
                (level(d, visiting | {name}) + 1 for d in deps if d in projects), default=0
            )
        return levels[name]

    def environment(name: str) -> str:
        if name == "render-lab-tasks-github":
            return "pypi"
        return "pypi-" + name.removeprefix("render-lab-").removeprefix("tasks-")

    result: list[Package] = []
    for name, project in projects.items():
        tier = level(name)
        if tier > 2:
            raise ValueError("Release workflow needs another dependency tier")
        result.append(
            {
                "name": name,
                "version": project["version"],
                "environment": environment(name),
                "tier": tier,
            }
        )
    return sorted(result, key=lambda p: (p["tier"], p["name"]))


def select(packages: list[Package], selection: str, version: str = "") -> list[Package]:
    names = {p["name"] for p in packages}
    requested = names if selection == "all" else {n.strip() for n in selection.split(",")}
    if not requested or requested - names:
        raise ValueError(f"Unknown package selection: {sorted(requested - names)}")
    selected = [p for p in packages if p["name"] in requested]
    if version and (len(selected) != 1 or selected[0]["version"] != version):
        raise ValueError("Expected version must match one selected package")
    return selected


def artifact_files(package: Package, directory: Path) -> list[Path]:
    stem = package["name"].replace("-", "_") + "-" + package["version"]
    paths = sorted(directory.glob(stem + "-*.whl")) + sorted(directory.glob(stem + ".tar.gz"))
    if len(paths) != 2 or sum(p.suffix == ".whl" for p in paths) != 1:
        raise ValueError(f"Expected exactly one wheel and sdist for {package['name']}")
    return paths


def stage(package: Package, source: Path, destination: Path) -> None:
    manifest = json.loads((source / "release-manifest.json").read_text())
    if package not in manifest["packages"]:
        raise ValueError("Package is not in the checked release manifest")
    paths = artifact_files(package, source)
    for path in paths:
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != manifest["sha256"].get(path.name):
            raise ValueError(f"Artifact hash mismatch: {path.name}")
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("Publish directory must start empty")
    for path in paths:
        shutil.copyfile(path, destination / path.name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "manifest", "stage"])
    parser.add_argument("--packages", default=os.getenv("RELEASE_PACKAGES", "all"))
    parser.add_argument("--version", default=os.getenv("EXPECTED_VERSION", ""))
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--destination", type=Path, default=Path("publish-dist"))
    args = parser.parse_args()
    selected = select(inventory(), args.packages, args.version)
    if args.command == "plan":
        print(json.dumps(selected, indent=2))
        if output := os.getenv("GITHUB_OUTPUT"):
            with Path(output).open("a") as stream:
                for tier in range(3):
                    rows = [p for p in selected if p["tier"] == tier]
                    stream.write(f"tier{tier}={json.dumps(rows, separators=(',', ':'))}\n")
    elif args.command == "manifest":
        hashes = {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for package in selected
            for path in artifact_files(package, args.dist)
        }
        (args.dist / "release-manifest.json").write_text(
            json.dumps(
                {"commit": os.getenv("GITHUB_SHA"), "packages": selected, "sha256": hashes},
                indent=2,
            )
            + "\n"
        )
    else:
        if len(selected) != 1:
            raise ValueError("Staging requires exactly one selected package")
        stage(selected[0], args.dist, args.destination)


if __name__ == "__main__":
    main()
