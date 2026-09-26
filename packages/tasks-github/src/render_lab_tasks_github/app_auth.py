"""GitHub App installation tokens, minted and cached per client."""

import asyncio
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import datetime

import httpx
import jwt
from render_lab_tasks_core.http import ApiError, enc, throw_if_not_ok

API_URL = "https://api.github.com"
API_HEADERS: Mapping[str, str] = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
APP_VARIABLES = ("GITHUB_APP_ID", "GITHUB_APP_PRIVATE_KEY", "GITHUB_APP_INSTALLATION_ID")
# Match @octokit/auth-app: GitHub can reject a new token until it replicates.
NEW_TOKEN_WINDOW_SECONDS = 5
REFRESH_BEFORE_EXPIRY_SECONDS = 60


class TokenExchangeError(ApiError):
    """GitHub rejected the request for an installation token."""


@dataclass(frozen=True)
class AppConfig:
    app_id: str
    private_key: str
    installation_id: str


def app_config_from_env(env: Mapping[str, str]) -> AppConfig | None:
    values = [env.get(name) or "" for name in APP_VARIABLES]
    if not any(values):
        return None
    if missing := [name for name, value in zip(APP_VARIABLES, values, strict=True) if not value]:
        raise ValueError(
            "GitHub App auth needs GITHUB_APP_ID, GITHUB_APP_PRIVATE_KEY, and "
            f"GITHUB_APP_INSTALLATION_ID. Missing: {', '.join(missing)}."
        )
    app_id, private_key, installation_id = values
    return AppConfig(app_id, private_key.replace("\\n", "\n"), installation_id)


class InstallationAuth:
    """Mints and caches one installation token. Construction reads no credentials."""

    def __init__(
        self,
        http: httpx.AsyncClient,
        app: AppConfig,
        *,
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.http, self.app, self.clock, self.sleep = http, app, clock, sleep
        self._lock = asyncio.Lock()
        self._token: str | None = None
        self._expires_at = 0.0
        self._minted_at: float | None = None

    async def token(self) -> str:
        async with self._lock:
            now = self.clock()
            if self._token is not None and self._expires_at - now > REFRESH_BEFORE_EXPIRY_SECONDS:
                return self._token
            # GitHub rejects a JWT that lasts more than 10 minutes. The earlier
            # iat allows for clock drift.
            signed = jwt.encode(
                {"iat": int(now) - 60, "exp": int(now) + 540, "iss": self.app.app_id},
                self.app.private_key,
                algorithm="RS256",
            )
            # Send through self.http: the HttpClient auth hook calls token().
            path = "/app/installations/" + enc(self.app.installation_id) + "/access_tokens"
            response = await self.http.post(
                API_URL + path, headers={**API_HEADERS, "Authorization": f"Bearer {signed}"}
            )
            try:
                await throw_if_not_ok(response, f"GitHub API {path}")
            except ApiError as error:
                raise TokenExchangeError(error.status, str(error)) from None
            raw = response.json()
            self._token = str(raw["token"])
            self._expires_at = datetime.fromisoformat(raw["expires_at"]).timestamp()
            # Start the new-token window after the response, as @octokit/auth-app does.
            self._minted_at = self.clock()
            return self._token

    async def retry_new_token[T](self, send: Callable[[], Awaitable[T]]) -> T:
        """Retry a 401 after 1, 2, 3... seconds while the token is less than 5 seconds old."""
        retries = 0
        while True:
            try:
                return await send()
            except (ApiError, httpx.HTTPStatusError) as error:
                status = error.status if isinstance(error, ApiError) else error.response.status_code
                if (
                    status != 401
                    or self._minted_at is None
                    or self.clock() - self._minted_at >= NEW_TOKEN_WINDOW_SECONDS
                ):
                    raise
                retries += 1
                await self.sleep(retries)
