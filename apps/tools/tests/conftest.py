"""A door, a fake auth-service and a fake facts-service in one process. No network, no model.

The fakes are ASGI apps reached through httpx2's ASGI transport. Tokens are signed with an RSA
key made for the test run, and the door reads the matching public key from the fake's JWKS.
"""
import base64
import contextlib
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx2
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from starlette.applications import Starlette
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

FIXTURES = Path(__file__).parent / "fixtures"
ISSUER = "http://auth.test"
AUDIENCE = "tool-door"
DOOR_URL = "http://127.0.0.1:8002"
KID = "test-key-1"
DOOR_SECRET = "door-secret-for-tests"


def fixture(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text())


# What the fake facts server answers, by the query it is sent (without `audience`).
ANSWERS = {
    (("amount", "3000"), ("service", "send to M-Pesa")): "ok",
    (("service", "pesalnk"),): "clarify",
    (("service", "send money"),): "needs_input",
    (("provider", "MTN MoMo"), ("service", "send to mobile wallet")): "not_listed",
    (("amount", "75000"), ("service", "send to M-Pesa")): "not_available",
    (("amount", "1000000"), ("service", "PesaLink")): "not_available_no_reason",
}


def _b64(number: int) -> str:
    raw = number.to_bytes((number.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


@dataclass
class Keys:
    private: rsa.RSAPrivateKey
    other: rsa.RSAPrivateKey

    def jwks(self) -> dict:
        numbers = self.private.public_key().public_numbers()
        return {"keys": [{"kty": "RSA", "kid": KID, "use": "sig", "alg": "RS256",
                          "n": _b64(numbers.n), "e": _b64(numbers.e)}]}

    def mint(self, *, client: str = "assistant-host", scopes=("tools.public", "tools.staff"),
             audience=AUDIENCE, issuer: str = ISSUER, lifetime: int = 300, kid: str = KID,
             wrong_key: bool = False, scope_as_string: bool = False) -> str:
        """A token shaped like auth-service's: `sub` is the client id, `aud` a string, `scope` a
        JSON array; no `client_id`, no `azp`, and a header of `kid` and `alg` only."""
        now = int(time.time())
        claims = {"iss": issuer, "sub": client, "aud": audience, "iat": now, "nbf": now,
                  "exp": now + lifetime, "jti": f"t-{time.monotonic_ns()}",
                  "scope": " ".join(scopes) if scope_as_string else list(scopes)}
        token = jwt.encode(claims, self.other if wrong_key else self.private, algorithm="RS256",
                           headers={"kid": kid, "typ": None})
        return token


@pytest.fixture(scope="session")
def keys() -> Keys:
    make = lambda: rsa.generate_private_key(public_exponent=65537, key_size=2048)  # noqa: E731
    return Keys(private=make(), other=make())


@dataclass
class Upstream:
    """The fake auth-service and facts-service, and what they were sent."""

    keys: Keys
    facts_calls: list[dict] = field(default_factory=list)
    token_requests: list[dict] = field(default_factory=list)
    jwks_fetches: int = 0
    facts_status: int | None = None        # force this status from the facts API
    token_status: int = 200
    door_token: str = ""

    def app(self) -> Starlette:
        async def jwks(request):
            self.jwks_fetches += 1
            return JSONResponse(self.keys.jwks())

        async def token(request):
            form = dict(await request.form())
            self.token_requests.append({"form": form, "authorization": request.headers.get("authorization")})
            # As auth-service does: the secret is taken from the body only, and Basic is refused
            # even when it is right. A scope that is not asked for is not granted.
            good = (form.get("grant_type") == "client_credentials" and form.get("client_id") == "tool-door"
                    and form.get("client_secret") == DOOR_SECRET)
            if self.token_status != 200 or request.headers.get("authorization") or not good:
                return JSONResponse({"error": "invalid_client"}, status_code=self.token_status if self.token_status != 200 else 401)
            scopes = tuple(str(form.get("scope", "")).split())
            self.door_token = self.keys.mint(client="tool-door", scopes=scopes, audience="facts-service")
            return JSONResponse({"access_token": self.door_token, "token_type": "Bearer", "expires_in": 299,
                                 "scope": " ".join(scopes)})

        async def fees(request):
            query = dict(request.query_params)
            self.facts_calls.append({"query": query, "authorization": request.headers.get("authorization"),
                                     "correlation": request.headers.get("x-correlation-id")})
            if self.facts_status is not None:
                return Response(status_code=self.facts_status)
            if request.headers.get("authorization") != f"Bearer {self.door_token}":
                return Response(status_code=401)
            key = tuple(sorted((k, v) for k, v in query.items() if k != "audience"))
            name = ANSWERS.get(key)
            if name is None:
                return JSONResponse({"code": "invalid_request", "fields": []}, status_code=400)
            return JSONResponse(fixture(name))

        return Starlette(routes=[Route("/oauth2/jwks", jwks), Route("/v1/token", token, methods=["POST"]),
                                 Route("/v1/facts/fees", fees)])


class Switchable(httpx2.AsyncBaseTransport):
    """An ASGI transport that can be switched off, to stand for a service that is down."""

    def __init__(self, app):
        self._inner = httpx2.ASGITransport(app=app)
        self.down = False
        self.slow = False

    async def handle_async_request(self, request):
        if self.down:
            raise httpx2.ConnectError("connection refused", request=request)
        if self.slow:
            raise httpx2.ReadTimeout("timed out", request=request)
        return await self._inner.handle_async_request(request)


@dataclass
class Harness:
    app: Starlette
    upstream: Upstream
    facts_transport: Switchable
    auth_transport: Switchable
    keys: Keys
    seen_headers: list[dict] = field(default_factory=list)

    def http(self, token: str | None = None, headers: dict | None = None) -> httpx2.AsyncClient:
        async def record(request):
            self.seen_headers.append({k.lower(): v for k, v in request.headers.items()})

        merged = dict(headers or {})
        if token is not None:
            merged["authorization"] = f"Bearer {token}"
        return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=self.app), base_url=DOOR_URL,
                                  headers=merged, event_hooks={"request": [record]})

    @contextlib.asynccontextmanager
    async def client(self, token: str | None = None, *, mode: str = "2026-07-28", headers: dict | None = None):
        from mcp import Client
        from mcp.client.streamable_http import streamable_http_client

        async with self.http(token, headers) as http:
            async with Client(streamable_http_client(f"{DOOR_URL}/mcp", http_client=http), mode=mode) as client:
                yield client


@contextlib.asynccontextmanager
async def running(keys: Keys, **settings_overrides):
    """A running door. Entered inside the test, so its task group lives in the test's own task."""
    from tools_door import log
    from tools_door.server import build_app
    from tools_door.settings import Settings

    log.configure()
    upstream = Upstream(keys)
    upstream_app = upstream.app()
    auth_transport, facts_transport = Switchable(upstream_app), Switchable(upstream_app)
    settings = Settings(**{
        "issuer": ISSUER, "jwks_url": "http://auth.test/oauth2/jwks", "audience": AUDIENCE,
        "facts_url": "http://facts.test", "token_url": "http://auth.test/v1/token",
        "client_id": "tool-door", "client_secret": DOOR_SECRET, **settings_overrides})
    async with httpx2.AsyncClient(transport=auth_transport) as auth_http, \
            httpx2.AsyncClient(transport=facts_transport) as facts_http:
        app = build_app(settings, auth_http=auth_http, facts_http=facts_http)
        async with app.router.lifespan_context(app):
            yield Harness(app=app, upstream=upstream, facts_transport=facts_transport,
                          auth_transport=auth_transport, keys=keys)


@pytest.fixture
def anyio_backend():
    return "asyncio"
