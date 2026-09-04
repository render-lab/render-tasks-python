"""Registration-free Twilio request signature validation."""

import base64
import hashlib
import hmac
import json
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

import httpx

from .types import VerifyWebhookInput


def verify_twilio_request(input: VerifyWebhookInput, auth_token: str) -> bool:
    if not input["signature"] or not auth_token:
        return False
    if input["contentType"] == "application/x-www-form-urlencoded":
        params = dict(parse_qsl(input["rawBody"], keep_blank_values=True))
    elif input["contentType"] == "application/json":
        params = {}
        expected_hash = dict(parse_qsl(urlsplit(input["url"]).query)).get("bodySHA256", "")
        if not hmac.compare_digest(
            hashlib.sha256(input["rawBody"].encode()).hexdigest().encode(), expected_hash.encode()
        ):
            return False
    else:
        raise ValueError(
            "Unsupported Twilio webhook content type: " + json.dumps(input["contentType"])
        )
    parsed = urlsplit(str(httpx.URL(input["url"])))
    if not parsed.hostname or parsed.scheme not in ("http", "https"):
        return False
    host = parsed.hostname.lower()
    if ":" in host:
        host = "[" + host + "]"
    credentials = parsed.netloc.rsplit("@", 1)[0] + "@" if "@" in parsed.netloc else ""
    netlocs = [
        credentials + host,
        credentials + host + ":" + str(parsed.port or (443 if parsed.scheme == "https" else 80)),
    ]
    suffix = "".join(key + params[key] for key in sorted(params))
    for netloc in netlocs:
        for query in (
            parsed.query,
            urlencode(
                parse_qsl(parsed.query, keep_blank_values=True), quote_via=quote, safe="~!*'()"
            ),
        ):
            url = urlunsplit((parsed.scheme, netloc, parsed.path or "/", query, parsed.fragment))
            expected = base64.b64encode(
                hmac.new(auth_token.encode(), (url + suffix).encode(), hashlib.sha1).digest()
            ).decode()
            if hmac.compare_digest(expected.encode(), input["signature"].encode()):
                return True
    return False
