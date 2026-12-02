"""The door: every tool is reached through it, over MCP, with the host's own token (FR-R-17).

There is no in-process shortcut to the facts or the knowledge service. The host fetches its own
client-credentials token, with the secret in the request body, and sends it as a header on the
HTTP client it gives the SDK (plan.md, "The door"). The turn's context travels in `_meta`, never
in an argument.
"""
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import MCPError

from assistant import CONTEXT_KEY, PROTOCOL_REVISION

_CODE = re.compile(r"^[a-z_]{1,40}$")
OUTCOMES = ("ok", "clarify", "needs_input", "not_listed", "not_available")


class DoorError(Exception):
    """A lookup gave no usable answer. `code` is safe to log and to return."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code if _CODE.match(code) else "door_failed"


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]


class Door(Protocol):
    async def tools(self, *, correlation: str) -> list[Tool]: ...

    async def call(self, name: str, arguments: dict[str, Any], *, context: dict[str, Any],
                   correlation: str) -> dict[str, Any]: ...


class HostToken:
    """The host's own token for the door, cached until shortly before it expires. Five minutes,
    no refresh token (contract §11.12): a new one is asked for."""

    def __init__(self, *, token_url: str, client_id: str, client_secret: str, scope: str,
                 http: httpx2.AsyncClient, margin: float = 30.0):
        self._token_url = token_url
        self._form = {"grant_type": "client_credentials", "client_id": client_id,
                      "client_secret": client_secret, "scope": scope}
        self._http = http
        self._margin = margin
        self._token: str | None = None
        self._expires_at = 0.0

    def forget(self) -> None:
        self._token = None

    async def get(self) -> str:
        if self._token is not None and time.monotonic() < self._expires_at:
            return self._token
        try:
            # In the body: auth-service refuses HTTP Basic (contract §11.11).
            response = await self._http.post(self._token_url, data=self._form)
        except httpx2.HTTPError as exc:
            raise DoorError("token_unreachable") from exc
        if response.status_code != 200:
            raise DoorError("token_refused")
        try:
            body = response.json()
            token, lifetime = body["access_token"], float(body.get("expires_in", 60))
        except (ValueError, KeyError, TypeError) as exc:
            raise DoorError("token_malformed") from exc
        if not isinstance(token, str) or not token:
            raise DoorError("token_malformed")
        self._token, self._expires_at = token, time.monotonic() + max(0.0, lifetime - self._margin)
        return token


def _leaves(exc: BaseException) -> list[BaseException]:
    if isinstance(exc, BaseExceptionGroup):
        return [leaf for inner in exc.exceptions for leaf in _leaves(inner)]
    return [exc]


def _door_error(exc: BaseException, statuses: list[int]) -> DoorError:
    """One code for whatever the SDK's client raised. The client runs in a task group, so a
    failure can arrive wrapped in an exception group. It reports a 401 as a plain protocol error
    (measured: MCPError -32603), so the HTTP status is read from the response itself."""
    leaves = _leaves(exc)
    for leaf in leaves:
        if isinstance(leaf, DoorError):
            return leaf
    if any(isinstance(leaf, (httpx2.TimeoutException, TimeoutError)) for leaf in leaves):
        return DoorError("door_timeout")
    if 401 in statuses:
        return DoorError("door_unauthorized")
    if any(isinstance(leaf, MCPError) for leaf in leaves) or any(status >= 400 for status in statuses):
        return DoorError("door_refused")
    return DoorError("door_unreachable")


class McpDoor:
    """The door, through the SDK's client pinned to the one revision. A connection is opened for
    each operation: the protocol is stateless, and a pinned client sends nothing on connect."""

    def __init__(self, *, url: str, token: HostToken,
                 http_factory: Callable[[dict[str, str]], httpx2.AsyncClient], timeout: float = 10.0):
        self._url = url
        self._token = token
        self._http_factory = http_factory
        self._timeout = timeout

    async def _headers(self, correlation: str) -> dict[str, str]:
        headers = {"authorization": f"Bearer {await self._token.get()}"}
        if correlation and correlation != "-":
            headers["x-correlation-id"] = correlation
        return headers

    def _watched(self, headers: dict[str, str], statuses: list[int]) -> httpx2.AsyncClient:
        http = self._http_factory(headers)

        async def record(response: httpx2.Response) -> None:
            statuses.append(response.status_code)

        http.event_hooks["response"] = [*http.event_hooks.get("response", []), record]
        return http

    async def tools(self, *, correlation: str) -> list[Tool]:
        headers = await self._headers(correlation)
        statuses: list[int] = []
        try:
            async with self._watched(headers, statuses) as http:
                async with Client(streamable_http_client(self._url, http_client=http), mode=PROTOCOL_REVISION,
                                  read_timeout_seconds=self._timeout) as client:
                    listing = await client.list_tools()
        except BaseException as exc:
            raise self._failed(exc, statuses) from None
        return [Tool(name=t.name, description=t.description or "", input_schema=t.input_schema)
                for t in listing.tools]

    async def call(self, name: str, arguments: dict[str, Any], *, context: dict[str, Any],
                   correlation: str) -> dict[str, Any]:
        headers = await self._headers(correlation)
        statuses: list[int] = []
        try:
            async with self._watched(headers, statuses) as http:
                async with Client(streamable_http_client(self._url, http_client=http), mode=PROTOCOL_REVISION,
                                  read_timeout_seconds=self._timeout) as client:
                    result = await client.call_tool(name, arguments, meta={CONTEXT_KEY: context})
        except BaseException as exc:
            raise self._failed(exc, statuses) from None
        answer = result.structured_content
        if result.is_error:
            code = answer.get("error", {}).get("code") if isinstance(answer, dict) else None
            raise DoorError(code if isinstance(code, str) else "door_tool_error")
        if not isinstance(answer, dict) or answer.get("outcome") not in OUTCOMES:
            raise DoorError("door_malformed")
        return answer

    def _failed(self, exc: BaseException, statuses: list[int]) -> DoorError:
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise exc
        import anyio
        if isinstance(exc, anyio.get_cancelled_exc_class()):
            raise exc
        error = _door_error(exc, statuses)
        if error.code == "door_unauthorized":
            self._token.forget()
        return error
