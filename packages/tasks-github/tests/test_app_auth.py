import asyncio

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from render_lab_tasks_core.http import ApiError
from render_lab_tasks_github.app_auth import AppConfig, app_config_from_env
from render_lab_tasks_github.client import GitHubClient

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_KEY = KEY.public_key()
START = 1_800_000_000.0


def pem(fmt=serialization.PrivateFormat.PKCS8):
    return KEY.private_bytes(serialization.Encoding.PEM, fmt, serialization.NoEncryption()).decode()


def app_env(**extra):
    return {
        "GITHUB_APP_ID": "123",
        "GITHUB_APP_PRIVATE_KEY": pem(),
        "GITHUB_APP_INSTALLATION_ID": "456",
        **extra,
    }


class Clock:
    def __init__(self):
        self.now = START
        self.sleeps = []

    def __call__(self):
        return self.now

    async def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def iso(timestamp):
    from datetime import UTC, datetime

    return datetime.fromtimestamp(timestamp, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeGitHub:
    """Mints numbered installation tokens and records every request."""

    def __init__(self, clock, *, api_statuses=(), exchange_status=201, exchange_seconds=0):
        self.clock = clock
        self.exchange_seconds = exchange_seconds
        self.api_statuses = list(api_statuses)
        self.exchange_status = exchange_status
        self.exchanges = []
        self.api_requests = []

    async def handler(self, request):
        if request.url.path == "/app/installations/456/access_tokens":
            self.exchanges.append(request)
            await asyncio.sleep(0)
            self.clock.now += self.exchange_seconds
            if self.exchange_status >= 400:
                return httpx.Response(self.exchange_status, json={"message": "Bad credentials"})
            return httpx.Response(
                self.exchange_status,
                json={
                    "token": f"ghs_{len(self.exchanges)}",
                    "expires_at": iso(self.clock() + 3600),
                },
            )
        self.api_requests.append(request)
        status = self.api_statuses.pop(0) if self.api_statuses else 200
        return httpx.Response(status, json={"message": "fixture"} if status >= 400 else _repo())


def _repo():
    return {"id": 1, "name": "r", "full_name": "o/r", "html_url": "https://github.com/o/r"}


def client(http, env, clock):
    return GitHubClient(http, env=env, clock=clock, sleep=clock.sleep)


async def get_repository(github):
    return await github.get_repository({"owner": "o", "repo": "r"})


def test_no_app_variables_returns_none():
    assert app_config_from_env({"GITHUB_TOKEN": "t"}) is None


@pytest.mark.parametrize(
    ("env", "missing"),
    [
        ({"GITHUB_APP_ID": "1"}, "GITHUB_APP_PRIVATE_KEY, GITHUB_APP_INSTALLATION_ID"),
        ({"GITHUB_APP_ID": "1", "GITHUB_APP_PRIVATE_KEY": "k"}, "GITHUB_APP_INSTALLATION_ID"),
    ],
)
def test_partial_app_variables_name_missing(env, missing):
    with pytest.raises(ValueError) as error:
        app_config_from_env(env)
    assert str(error.value) == (
        "GitHub App auth needs GITHUB_APP_ID, GITHUB_APP_PRIVATE_KEY, and "
        f"GITHUB_APP_INSTALLATION_ID. Missing: {missing}."
    )


def test_escaped_newlines_become_newlines():
    config = app_config_from_env(
        {
            "GITHUB_APP_ID": "1",
            "GITHUB_APP_PRIVATE_KEY": "-----BEGIN-----\\nabc\\n-----END-----",
            "GITHUB_APP_INSTALLATION_ID": "2",
        }
    )
    assert config == AppConfig("1", "-----BEGIN-----\nabc\n-----END-----", "2")


@pytest.mark.parametrize(
    "fmt", [serialization.PrivateFormat.PKCS8, serialization.PrivateFormat.TraditionalOpenSSL]
)
async def test_first_operation_exchanges_signed_jwt(fmt):
    clock = Clock()
    fake = FakeGitHub(clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(GITHUB_APP_PRIVATE_KEY=pem(fmt)), clock)
        await get_repository(github)
    [exchange] = fake.exchanges
    assert exchange.method == "POST"
    scheme, token = exchange.headers["authorization"].split(" ")
    assert scheme == "Bearer"
    claims = jwt.decode(
        token, PUBLIC_KEY, algorithms=["RS256"], options={"verify_exp": False, "verify_iat": False}
    )
    assert claims == {"iss": "123", "iat": int(START) - 60, "exp": int(START) + 540}
    assert fake.api_requests[0].headers["authorization"] == "Bearer ghs_1"


async def test_token_is_cached_until_sixty_seconds_before_expiry():
    clock = Clock()
    fake = FakeGitHub(clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        await get_repository(github)
        await get_repository(github)
        assert len(fake.exchanges) == 1
        clock.now += 3600 - 60
        await get_repository(github)
    assert len(fake.exchanges) == 2
    assert fake.api_requests[-1].headers["authorization"] == "Bearer ghs_2"


async def test_concurrent_operations_mint_one_token():
    clock = Clock()
    fake = FakeGitHub(clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        await asyncio.gather(get_repository(github), get_repository(github))
    assert len(fake.exchanges) == 1


async def test_app_variables_win_over_token_for_direct_requests():
    clock = Clock()
    fake = FakeGitHub(clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(GITHUB_TOKEN="pat"), clock)
        await github.add_labels("o", "r", 1, ["bug"])
    assert fake.api_requests[0].headers["authorization"] == "Bearer ghs_1"


async def test_partial_app_variables_fail_on_first_operation():
    clock = Clock()
    fake = FakeGitHub(clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, {"GITHUB_APP_ID": "123", "GITHUB_TOKEN": "pat"}, clock)
        with pytest.raises(ValueError, match="Missing: GITHUB_APP_PRIVATE_KEY"):
            await get_repository(github)
    assert fake.api_requests == []


async def test_unauthorized_right_after_mint_is_retried():
    clock = Clock()
    fake = FakeGitHub(clock, api_statuses=[401, 401])
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        assert (await get_repository(github))["repository"]["fullName"] == "o/r"
    assert clock.sleeps == [1, 2]
    assert len(fake.api_requests) == 3
    assert len(fake.exchanges) == 1


async def test_unauthorized_direct_request_right_after_mint_is_retried():
    clock = Clock()
    fake = FakeGitHub(clock, api_statuses=[401])
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        await github.add_labels("o", "r", 1, ["bug"])
    assert clock.sleeps == [1]
    assert len(fake.api_requests) == 2


async def test_unauthorized_retries_stop_after_five_seconds():
    clock = Clock()
    fake = FakeGitHub(clock, api_statuses=[401] * 10)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        with pytest.raises(ApiError) as error:
            await get_repository(github)
    assert error.value.status == 401
    assert clock.sleeps == [1, 2, 3]


async def test_unauthorized_with_older_token_is_not_retried():
    clock = Clock()
    fake = FakeGitHub(clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        await get_repository(github)
        clock.now += 6
        fake.api_statuses = [401]
        with pytest.raises(ApiError):
            await get_repository(github)
    assert clock.sleeps == []


async def test_unauthorized_with_personal_token_is_not_retried():
    clock = Clock()
    fake = FakeGitHub(clock, api_statuses=[401])
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, {"GITHUB_TOKEN": "pat"}, clock)
        with pytest.raises(ApiError):
            await get_repository(github)
    assert clock.sleeps == []
    assert fake.api_requests[0].headers["authorization"] == "Bearer pat"


async def test_failed_exchange_raises_api_error_with_status():
    clock = Clock()
    fake = FakeGitHub(clock, exchange_status=401)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        with pytest.raises(ApiError) as error:
            await get_repository(github)
    assert error.value.status == 401
    assert "Bad credentials" in str(error.value)
    assert fake.api_requests == []
    assert clock.sleeps == []


async def test_retry_window_starts_after_exchange_response():
    clock = Clock()
    fake = FakeGitHub(clock, api_statuses=[401, 401, 401], exchange_seconds=3)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        await get_repository(github)
    assert clock.sleeps == [1, 2, 3]


async def test_unauthorized_at_five_seconds_is_not_retried():
    clock = Clock()
    fake = FakeGitHub(clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        await get_repository(github)
        clock.now += 5
        fake.api_statuses = [401]
        with pytest.raises(ApiError):
            await get_repository(github)
    assert clock.sleeps == []


async def test_search_reports_failed_exchange():
    clock = Clock()
    fake = FakeGitHub(clock, exchange_status=401)
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)) as http:
        github = client(http, app_env(), clock)
        with pytest.raises(ApiError, match="Bad credentials"):
            await github.search_code({"query": "x"})
