"""Build sdists/wheels and verify each pack outside the editable workspace."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str, cwd: Path) -> None:
    subprocess.run(args, cwd=cwd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dist-dir", type=Path, help="Verify existing release artifacts without rebuilding them"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="render-tasks-wheels-") as directory:
        temp = Path(directory)
        dist = args.dist_dir.resolve() if args.dist_dir else temp / "dist"
        if args.dist_dir is None:
            run("uv", "build", "--all-packages", "--out-dir", str(dist), cwd=ROOT)
        wheels = sorted(dist.glob("*.whl"))
        if not wheels:
            raise RuntimeError("No wheels were built")
        modules = []
        for wheel in wheels:
            module = wheel.name.split("-", 1)[0]
            with zipfile.ZipFile(wheel) as archive:
                has_webhooks = f"{module}/webhooks.py" in archive.namelist()
                has_tasks = f"{module}/tasks.py" in archive.namelist()
                if has_tasks:
                    modules.append(module)
                if f"{module}/py.typed" not in archive.namelist():
                    raise RuntimeError(f"{wheel.name} is missing py.typed")
                metadata_path = next(
                    name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
                )
                metadata = BytesParser().parsebytes(archive.read(metadata_path))
                if metadata["License-Expression"] != "MIT":
                    raise RuntimeError(f"{wheel.name} does not declare MIT licensing")
                license_path = metadata_path.removesuffix("METADATA") + "licenses/LICENSE"
                if archive.read(license_path) != (ROOT / "LICENSE").read_bytes():
                    raise RuntimeError(f"{wheel.name} has a missing or inconsistent license")
            env = temp / module
            run("uv", "venv", "--python", sys.executable, str(env), cwd=temp)
            python = str(env / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
            run(
                "uv",
                "pip",
                "install",
                "--python",
                python,
                "--find-links",
                str(dist),
                str(wheel),
                cwd=temp,
            )
            run("uv", "pip", "check", "--python", python, cwd=temp)
            code = (
                f"import {module}, sys; "
                "assert 'render' not in sys.modules; "
                + (
                    f"import {module}.webhooks; assert 'render' not in sys.modules; "
                    if has_webhooks
                    else ""
                )
                + (f"from {module}.tasks import app; print(app); " if has_tasks else "")
                + f"assert '.venv' not in {module}.__file__; "
                "print('Verified import')"
            )
            run(python, "-I", "-c", code, cwd=temp)
        combined = temp / "combined"
        run("uv", "venv", "--python", sys.executable, str(combined), cwd=temp)
        python = str(combined / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
        run("uv", "pip", "install", "--python", python, *(str(w) for w in wheels), cwd=temp)
        imports = "\n".join(
            f"from {module}.tasks import app as app{i}" for i, module in enumerate(modules)
        )
        apps = ", ".join(f"app{i}" for i in range(len(modules)))
        if modules:
            inventory = json.loads((ROOT / "parity.json").read_text())["packages"]
            count = sum(len(p["tasks"]) for p in inventory if p["pythonImport"] in modules)
            code = (
                f"from render import Workflows\n{imports}\n"
                f"combined = Workflows.from_workflows({apps})\n"
                f"assert len(combined._registry.get_task_names()) == {count}\n"
                "print('Verified combined task registry', "
                "len(combined._registry.get_task_names()))"
            )
            run(python, "-I", "-c", code, cwd=temp)
        else:
            print("Supporting packages only: no task composition to check.")
        print(f"Verified {len(wheels)} independent wheels and combined installation.")


if __name__ == "__main__":
    main()
