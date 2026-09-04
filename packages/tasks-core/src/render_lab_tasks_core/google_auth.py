"""Lazy Google OAuth access tokens with a client-lifetime refresh cache."""

import asyncio
import math
import os
import time
from collections.abc import Callable, Mapping
from contextlib import suppress

import httpx

from .http import loads_json

TOKEN_URL = "https://oauth2.googleapis.com/token"


class GoogleAccessToken:
    def __init__(
        self,
        http: httpx.AsyncClient,
        env: Mapping[str, str] | None = None,
        *,
        now: Callable[[], float] = time.time,
    ) -> None:
        self.http = http
        self.env = os.environ if env is None else env
        self.now = now
        self._cached: tuple[str, float] | None = None
        self._in_flight: asyncio.Task[str] | None = None
        self._waiters: dict[asyncio.Task[str], int] = {}

    async def _mint(self) -> str:
        response = await self.http.post(
            TOKEN_URL,
            data={
                "client_id": self.env["GOOGLE_CLIENT_ID"],
                "client_secret": self.env["GOOGLE_CLIENT_SECRET"],
                "refresh_token": self.env["GOOGLE_REFRESH_TOKEN"],
                "grant_type": "refresh_token",
            },
        )
        if not response.is_success:
            # OAuth responses may echo secrets. Report status without the raw body.
            raise RuntimeError(f"Google OAuth token exchange failed ({response.status_code})")
        try:
            data = loads_json(response.content)
        except ValueError as error:
            raise ValueError("Google OAuth token exchange returned unparseable JSON") from error
        token = data.get("access_token") if isinstance(data, dict) else None
        if not isinstance(token, str) or not token:
            raise ValueError(
                "Google OAuth token exchange returned no access_token. Check GOOGLE_REFRESH_TOKEN."
            )
        ttl = data.get("expires_in", 3600)
        if ttl is None:
            ttl = 3600
        if (
            isinstance(ttl, bool)
            or not isinstance(ttl, (int, float))
            or not math.isfinite(ttl)
            or ttl < 0
        ):
            raise ValueError("Google OAuth token exchange returned invalid expires_in")
        self._cached = token, self.now() + max(0, ttl - 60)
        return token

    async def __call__(self) -> str:
        direct = self.env.get("GOOGLE_ACCESS_TOKEN")
        if direct:
            return direct
        if not all(
            self.env.get(k)
            for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN")
        ):
            raise ValueError(
                "GOOGLE_ACCESS_TOKEN is required for the Google tasks. Alternatively set "
                "GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_REFRESH_TOKEN "
                "to mint one from a refresh token."
            )
        if self._cached and self.now() < self._cached[1]:
            return self._cached[0]
        if self._in_flight is None:
            self._in_flight = asyncio.create_task(self._mint())
        task = self._in_flight
        self._waiters[task] = self._waiters.get(task, 0) + 1
        try:
            return await asyncio.shield(task)
        finally:
            remaining = self._waiters[task] - 1
            if remaining:
                self._waiters[task] = remaining
            else:
                del self._waiters[task]
                # Retire before awaiting cancellation: a new caller needs a new refresh.
                if self._in_flight is task:
                    self._in_flight = None
                if not task.done():
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task

    async def headers(self) -> dict[str, str]:
        return {"authorization": "Bearer " + await self()}
