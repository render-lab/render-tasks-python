"""Vectors produced by executing the pinned TypeScript webhook modules."""

import importlib
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

DATA = json.loads((Path(__file__).parents[1] / "scripts/fixtures/webhooks.json").read_text())


def make_adapter(fixture, *, use_env=False):
    module = importlib.import_module(f"render_lab_tasks_{fixture['vendor']}.webhooks")
    options = fixture["options"]
    kwargs = {}
    aliases = {"authToken": "auth_token", "apiSecret": "api_secret", "contentType": "content_type"}
    for key in ["secret", "authToken", "apiSecret", "contentType", "url", "path"]:
        if key in options:
            kwargs[aliases.get(key, key)] = options[key]
    if fixture["vendor"] in {"cloudinary", "twilio"}:
        kwargs.pop("secret", None)
    if fixture["vendor"] != "twilio":
        kwargs.pop("auth_token", None)
    if fixture["vendor"] != "cloudinary":
        kwargs.pop("api_secret", None)
    if use_env:
        for name in ["secret", "auth_token", "api_secret"]:
            kwargs.pop(name, None)
    clock = options["nowMs"]
    if fixture["vendor"] == "exa":
        kwargs["now_seconds"] = lambda: clock // 1000
    elif fixture["vendor"] == "zendesk":
        kwargs["now"] = lambda: datetime.fromtimestamp(clock / 1000, UTC)
    elif fixture["vendor"] in {"contentful", "workos", "replicate", "cloudinary", "elevenlabs"}:
        kwargs["now"] = lambda: clock
    return getattr(module, fixture["pythonAdapter"])(
        lambda event: {"task": "events.handle", "args": [event]}, **kwargs
    )


@pytest.mark.parametrize("fixture", DATA["fixtures"], ids=lambda f: f"{f['vendor']}:{f['name']}")
def test_actual_ts_signature_and_mapping_contract(fixture):
    adapter = make_adapter(fixture)
    assert adapter.verify(fixture["request"]) is fixture["expected"]["valid"]
    assert (
        adapter.map({"headers": fixture["request"]["headers"], "body": fixture["body"]})
        == fixture["expected"]["mapped"]
    )


@pytest.mark.parametrize(
    "fixture", [f for f in DATA["fixtures"] if f["name"] == "valid"], ids=lambda f: f["vendor"]
)
def test_credentials_are_read_at_verification_time(fixture, monkeypatch):
    monkeypatch.delenv(fixture["env"], raising=False)
    adapter = make_adapter(fixture, use_env=True)
    assert not adapter.verify(fixture["request"])
    options = fixture["options"]
    key = options.get("authToken", options.get("apiSecret", options["secret"]))
    monkeypatch.setenv(fixture["env"], key)
    assert adapter.verify(fixture["request"])
    monkeypatch.setenv(fixture["env"], "wrong")
    assert not adapter.verify(fixture["request"])


def test_every_webhook_subpath_is_registration_free_in_fresh_process():
    vendors = sorted({fixture["vendor"] for fixture in DATA["fixtures"]})
    code = (
        "import importlib, sys\n"
        + "\n".join(
            f'importlib.import_module("render_lab_tasks_{vendor}.webhooks")' for vendor in vendors
        )
        + '\nassert "render" not in sys.modules\n'
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code], env=os.environ.copy(), capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
