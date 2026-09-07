import hashlib
import json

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
    assert select(packages, "render-lab-tasks-core", "0.1.1") == [by_name["render-lab-tasks-core"]]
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
    names = ["render_lab_tasks_core-0.1.1-py3-none-any.whl", "render_lab_tasks_core-0.1.1.tar.gz"]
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
