"""Plan dependency-ordered releases and select exact checked artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


class Package(TypedDict):
    name: str
    version: str
    environment: str
    tier: int
    dependencies: list[str]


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
                "dependencies": [
                    dependency
                    for requirement in project.get("dependencies", [])
                    if (dependency := re.split(r"[<>=!~;\[ ]", requirement)[0]) in projects
                ],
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


def verify_prerequisites(
    selected: list[Package], packages: list[Package], published: Callable[[str, str], bool]
) -> None:
    chosen = {package["name"] for package in selected}
    by_name = {package["name"]: package for package in packages}
    omitted: set[str] = set()

    def visit(name: str) -> None:
        for dependency in by_name[name]["dependencies"]:
            if dependency not in chosen and dependency not in omitted:
                omitted.add(dependency)
                visit(dependency)

    for name in chosen:
        visit(name)
    for name in sorted(omitted):
        version = by_name[name]["version"]
        if not published(name, version):
            raise ValueError(
                f"Unpublished prerequisite: {name}=={version}. Include it in this release "
                "or publish it first."
            )


def published_on_pypi(name: str, version: str) -> bool:
    try:
        with urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=30) as response:
            data = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return False
        raise
    kinds = {row["packagetype"] for row in data["urls"] if not row.get("yanked")}
    return {"bdist_wheel", "sdist"} <= kinds


def artifact_files(package: Package, directory: Path) -> list[Path]:
    stem = package["name"].replace("-", "_") + "-" + package["version"]
    paths = sorted(directory.glob(stem + "-*.whl")) + sorted(directory.glob(stem + ".tar.gz"))
    if len(paths) != 2 or sum(p.suffix == ".whl" for p in paths) != 1:
        raise ValueError(f"Expected exactly one wheel and sdist for {package['name']}")
    return paths


def registry_hashes(name: str, version: str) -> dict[str, str]:
    try:
        with urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=30) as response:
            data = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return {}
        raise
    return {row["filename"]: row["digests"]["sha256"] for row in data["urls"]}


def stage(
    package: Package,
    source: Path,
    destination: Path,
    existing: dict[str, str] | None = None,
) -> int:
    manifest = json.loads((source / "release-manifest.json").read_text())
    if package not in manifest["packages"]:
        raise ValueError("Package is not in the checked release manifest")
    paths = artifact_files(package, source)
    for path in paths:
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != manifest["sha256"].get(path.name):
            raise ValueError(f"Artifact hash mismatch: {path.name}")
    existing = existing or {}
    expected_names = {path.name for path in paths}
    if set(existing) - expected_names:
        raise ValueError("PyPI contains unexpected artifacts for this release version")
    for name, digest in existing.items():
        if digest != manifest["sha256"].get(name):
            raise ValueError(f"Existing PyPI artifact differs from the checked release: {name}")
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("Publish directory must start empty")
    missing = [path for path in paths if path.name not in existing]
    for path in missing:
        shutil.copyfile(path, destination / path.name)
    return len(missing)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "prerequisites", "manifest", "stage"])
    parser.add_argument("--packages", default=os.getenv("RELEASE_PACKAGES", "all"))
    parser.add_argument("--version", default=os.getenv("EXPECTED_VERSION", ""))
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--destination", type=Path, default=Path("publish-dist"))
    parser.add_argument("--resume", action="store_true", help="Verify existing PyPI hashes first")
    args = parser.parse_args()
    packages = inventory()
    selected = select(packages, args.packages, args.version)
    if args.command == "plan":
        print(json.dumps(selected, indent=2))
        if output := os.getenv("GITHUB_OUTPUT"):
            with Path(output).open("a") as stream:
                for tier in range(3):
                    rows = [p for p in selected if p["tier"] == tier]
                    stream.write(f"tier{tier}={json.dumps(rows, separators=(',', ':'))}\n")
    elif args.command == "prerequisites":
        verify_prerequisites(selected, packages, published_on_pypi)
        print("All omitted workspace prerequisites are published at their planned versions.")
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
        package = selected[0]
        existing = registry_hashes(package["name"], package["version"]) if args.resume else None
        count = stage(package, args.dist, args.destination, existing)
        print(f"Staged {count} missing checked artifact(s) for {package['name']}")
        if output := os.getenv("GITHUB_OUTPUT"):
            with Path(output).open("a") as stream:
                stream.write(f"has_artifacts={'true' if count else 'false'}\n")


if __name__ == "__main__":
    main()
