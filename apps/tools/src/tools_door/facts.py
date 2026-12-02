"""The facts API, called with the door's own token (FR-R-12, contract §9).

The caller's token never reaches this module. The door asks auth-service for a token of its
own, for the facts service, and keeps it until shortly before it expires.
"""
import time
from typing import Any

import httpx2

OUTCOMES = ("ok", "clarify", "needs_input", "not_listed", "not_available")


class FactsError(Exception):
    """The facts API gave no usable answer. `code` is safe to log and to return."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class DoorToken:
    """A client-credentials token for the facts service, cached."""

    def __init__(self, *, token_url: str, client_id: str, client_secret: str, scope: str,
                 http: httpx2.AsyncClient, margin: float = 30.0):
        self._token_url = token_url
        self._client_id = client_id
        self._client_secret = client_secret
        self._scope = scope
        self._http = http
        self._margin = margin
        self._token: str | None = None
        self._expires_at = 0.0

    async def get(self) -> str:
        if self._token is None or time.monotonic() >= self._expires_at:
            await self._fetch()
        assert self._token is not None
        return self._token

    def forget(self) -> None:
        self._token = None

    async def _fetch(self) -> None:
        try:
            # The secret goes in the request body: auth-service answers HTTP Basic with 401 even
            # when the secret is right (contract §11). A scope has to be asked for to be granted.
            response = await self._http.post(
                self._token_url,
                data={"grant_type": "client_credentials", "client_id": self._client_id,
                      "client_secret": self._client_secret, "scope": self._scope},
            )
        except httpx2.HTTPError as exc:
            raise FactsError("token_unreachable") from exc
        if response.status_code != 200:
            raise FactsError("token_refused")
        try:
            body = response.json()
            token, lifetime = body["access_token"], float(body.get("expires_in", 60))
        except (ValueError, KeyError, TypeError) as exc:
            raise FactsError("token_malformed") from exc
        if not isinstance(token, str) or not token:
            raise FactsError("token_malformed")
        self._token = token
        self._expires_at = time.monotonic() + max(0.0, lifetime - self._margin)


class Facts:
    def __init__(self, *, base_url: str, token: DoorToken, http: httpx2.AsyncClient):
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._http = http

    async def fees(self, params: dict[str, Any], *, correlation: str | None = None) -> dict[str, Any]:
        """GET /v1/facts/fees. Returns the answer exactly as the facts API gave it."""
        response = await self._get("/v1/facts/fees", params, correlation)
        if response.status_code == 401:
            # The token may have been revoked or the keys rotated: ask once more with a new one.
            self._token.forget()
            response = await self._get("/v1/facts/fees", params, correlation)
        if response.status_code in (401, 403):
            raise FactsError("facts_unauthorized")
        if 400 <= response.status_code < 500:
            raise FactsError("facts_rejected")
        if response.status_code != 200:
            raise FactsError("facts_failed")
        try:
            answer = response.json()
        except ValueError as exc:
            raise FactsError("facts_malformed") from exc
        if not isinstance(answer, dict) or answer.get("outcome") not in OUTCOMES:
            raise FactsError("facts_malformed")
        return answer

    async def _get(self, path: str, params: dict[str, Any], correlation: str | None) -> httpx2.Response:
        headers = {"Authorization": f"Bearer {await self._token.get()}"}
        if correlation and correlation != "-":
            headers["X-Correlation-Id"] = correlation
        try:
            return await self._http.get(self._base_url + path, params=params, headers=headers)
        except httpx2.TimeoutException as exc:
            raise FactsError("facts_timeout") from exc
        except httpx2.HTTPError as exc:
            raise FactsError("facts_unreachable") from exc
