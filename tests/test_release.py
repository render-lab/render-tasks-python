import hashlib
import json
from pathlib import Path

import pytest

from scripts.release import artifact_files, inventory, select, stage


def test_complete_release_order_and_existing_publisher_identities():
    packages = inventory()
    assert len(packages) == 51
    by_name = {p["name"]: p for p in packages}
    assert by_name["render-lab-tasks-core"]["tier"] < by_name["render-lab-media-contract"]["tier"]
    assert (
        by_name["render-lab-media-contract"]["tier"]
        < by_name["render-lab-tasks-cloudinary"]["tier"]
    )
    assert by_name["render-lab-tasks-llm"]["tier"] < by_name["render-lab-tasks-agent"]["tier"]
    assert by_name["render-lab-tasks-github"]["environment"] == "pypi"
    assert len({p["environment"] for p in packages}) == 51
    core = by_name["render-lab-tasks-core"]
    assert select(packages, core["name"], core["version"]) == [core]
    with pytest.raises(ValueError):
        select(packages, "../../unknown")
    with pytest.raises(ValueError):
        select(packages, "render-lab-tasks-core", "0.1.0")
    with pytest.raises(ValueError):
        select(packages, "all", "0.1.0")


def test_staging_rejects_tampering_and_selects_only_checked_package(tmp_path):
    package = select(inventory(), "render-lab-tasks-core")[0]
    source = tmp_path / "checked"
    source.mkdir()
    stem = f"render_lab_tasks_core-{package['version']}"
    names = [f"{stem}-py3-none-any.whl", f"{stem}.tar.gz"]
    for name in names:
        (source / name).write_bytes(b"checked")
    (source / "other.whl").write_bytes(b"unrelated")
    manifest = {
        "packages": [package],
        "sha256": {n: hashlib.sha256(b"checked").hexdigest() for n in names},
    }
    (source / "release-manifest.json").write_text(json.dumps(manifest))
    destination = tmp_path / "publish"
    stage(package, source, destination)
    assert sorted(p.name for p in destination.iterdir()) == sorted(names)
    with pytest.raises(ValueError, match="empty"):
        stage(package, source, destination)
    (source / names[0]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        stage(package, source, tmp_path / "new")
    (source / names[0]).unlink()
    with pytest.raises(ValueError, match="exactly one"):
        artifact_files(package, source)


def test_subset_requires_every_omitted_prerequisite_to_be_published():
    from scripts.release import verify_prerequisites

    packages = inventory()
    agent = select(packages, "render-lab-tasks-agent")
    with pytest.raises(ValueError, match="Unpublished prerequisite"):
        verify_prerequisites(agent, packages, lambda name, version: False)
    checked = []
    verify_prerequisites(
        agent, packages, lambda name, version: checked.append((name, version)) or True
    )
    versions = {p["name"]: p["version"] for p in packages}
    assert sorted(checked) == [
        ("render-lab-tasks-core", versions["render-lab-tasks-core"]),
        ("render-lab-tasks-llm", versions["render-lab-tasks-llm"]),
    ]
    verify_prerequisites(packages, packages, lambda name, version: False)


def test_cycles_and_unsupported_dependency_depth_fail_closed(tmp_path):
    def project(name, deps):
        folder = tmp_path / "packages" / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "pyproject.toml").write_text(
            '[project]\nname = "'
            + name
            + '"\nversion = "0.1.0"\ndependencies = '
            + json.dumps(deps)
        )

    project("a", ["b>=0.1"])
    project("b", ["a>=0.1"])
    with pytest.raises(ValueError, match="Circular"):
        inventory(tmp_path)
    project("b", ["c>=0.1"])
    project("c", ["d>=0.1"])
    project("d", [])
    with pytest.raises(ValueError, match="another dependency tier"):
        inventory(tmp_path)


def test_manifest_cannot_authorize_an_unselected_package(tmp_path):
    package = select(inventory(), "render-lab-tasks-core")[0]
    (tmp_path / "release-manifest.json").write_text(json.dumps({"packages": [], "sha256": {}}))
    with pytest.raises(ValueError, match="not in the checked"):
        stage(package, tmp_path, tmp_path / "publish")


def test_partial_upload_recovery_checks_registry_hashes_before_omitting_files(tmp_path):
    package = select(inventory(), "render-lab-tasks-core")[0]
    stem = f"render_lab_tasks_core-{package['version']}"
    names = [f"{stem}-py3-none-any.whl", f"{stem}.tar.gz"]
    digest = hashlib.sha256(b"checked").hexdigest()
    for name in names:
        (tmp_path / name).write_bytes(b"checked")
    (tmp_path / "release-manifest.json").write_text(
        json.dumps({"packages": [package], "sha256": {name: digest for name in names}})
    )
    destination = tmp_path / "partial"
    assert stage(package, tmp_path, destination, {names[0]: digest}) == 1
    assert [p.name for p in destination.iterdir()] == [names[1]]
    assert stage(package, tmp_path, tmp_path / "complete", {name: digest for name in names}) == 0
    with pytest.raises(ValueError, match="differs from the checked"):
        stage(package, tmp_path, tmp_path / "conflict", {names[0]: "wrong"})
    with pytest.raises(ValueError, match="unexpected artifacts"):
        stage(package, tmp_path, tmp_path / "extra", {"unknown.whl": digest})


def test_readme_install_pins_match_package_versions():
    import re

    for package in inventory():
        readme = (
            Path(__file__).resolve().parents[1]
            / "packages"
            / package["name"].removeprefix("render-lab-")
            / "README.md"
        )
        text = readme.read_text()
        pins = re.findall(r"pip install " + re.escape(package["name"]) + r"==([\w.]+)", text)
        assert all(version == package["version"] for version in pins), readme
