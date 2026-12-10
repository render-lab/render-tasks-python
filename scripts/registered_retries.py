"""Export the effective retry policies from the installed task registries."""

import importlib
import json
from pathlib import Path

from render import Workflows


def main() -> None:
    inventory = json.loads((Path(__file__).resolve().parents[1] / "parity.json").read_text())
    apps = [
        importlib.import_module(f"{pack['pythonImport']}.tasks").app
        for pack in inventory["packages"]
        if pack["tasks"]
    ]
    registry = Workflows.from_workflows(*apps)._registry
    policies = {}
    for name in registry.get_task_names():
        task = registry.get_task(name)
        if task is None or task.options.retry is None:
            raise ValueError(f"{name} must declare a retry policy")
        retry = task.options.retry
        policies[name] = (
            [retry.max_retries, retry.wait_duration_ms, retry.backoff_scaling]
            if retry.max_retries
            else [0]
        )
    print(json.dumps(policies, sort_keys=True))


if __name__ == "__main__":
    main()
