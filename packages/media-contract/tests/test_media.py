import base64
import json
import subprocess
import sys

import pytest
from render_lab_media_contract import (
    MAX_INLINE_MEDIA_BYTES,
    assert_inline_byte_count,
    assert_media_destination,
    assert_media_source,
)


def source(data):
    return {
        "kind": "dataUri",
        "contentType": "audio/wav",
        "dataUri": "data:audio/wav;base64," + base64.b64encode(data).decode(),
        "byteCount": len(data),
    }


@pytest.mark.parametrize("data", [b"a", b"\0\xff", b"x" * MAX_INLINE_MEDIA_BYTES])
def test_valid_data_uri(data):
    assert_media_source(source(data))


@pytest.mark.parametrize(
    "count", [0, -1, 0.5, True, float("nan"), float("inf"), MAX_INLINE_MEDIA_BYTES + 1]
)
def test_inline_count_rejected(count):
    with pytest.raises(ValueError):
        assert_inline_byte_count(count)


def test_dishonest_count_and_oversized_data():
    small = source(b"abc")
    small["byteCount"] = 1
    with pytest.raises(ValueError, match="decoded length 3"):
        assert_media_source(small)
    large = source(b"x" * (MAX_INLINE_MEDIA_BYTES + 10))
    large["byteCount"] = 1
    with pytest.raises(ValueError, match="limit"):
        assert_media_source(large)


@pytest.mark.parametrize("payload", ["!!!", "YQ", "YQ===", "Y Q=="])
def test_malformed_base64(payload):
    item = source(b"a")
    item["dataUri"] = "data:audio/wav;base64," + payload
    with pytest.raises(ValueError, match="base64"):
        assert_media_source(item)


def test_https_sources_and_destination_secrecy():
    assert_media_source({"kind": "url", "url": "https://example.com/a"})
    for url in ["http://example.com/a", "https://", "https://[bad?secret=abc", "file:///secret"]:
        with pytest.raises(ValueError) as error:
            assert_media_destination(
                {"kind": "signedPut", "reference": "asset", "url": url, "maxBytes": 5}
            )
        assert url not in str(error.value)
    assert_media_destination(
        {
            "kind": "signedPut",
            "reference": "asset",
            "url": "https://example.com/?token=secret",
            "maxBytes": 104857600,
        }
    )


def test_import_does_not_load_render_or_read_secrets():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import render_lab_media_contract, sys, json; "
            "print(json.dumps('render' in sys.modules))",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) is False
