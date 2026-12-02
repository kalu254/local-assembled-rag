"""Who is calling, and what they may call (FR-R-09, contract §4.2).

The door is a resource server. A caller's token must be signed by the bank's auth-service,
name it as the issuer, be unexpired, and have been issued for the door: its audience is checked
here, because the MCP SDK does not check it (NOTES.md, "The audience").
"""
import time
from typing import Any

import httpx2
import jwt
from mcp.server.auth.provider import AccessToken

SCOPE_PUBLIC = "tools.public"
SCOPE_STAFF = "tools.staff"

# Tier 0, by scope. A scope names tools; `tools.staff` names the same tools at staff audience.
# Only the tools that are built are listed: a tool appears here in the milestone that adds it.
_TOOLS_BY_SCOPE: dict[str, tuple[str, ...]] = {
    SCOPE_PUBLIC: ("lookup_fee",),
    SCOPE_STAFF: ("lookup_fee",),
}


def tools_for(scopes: list[str]) -> list[str]:
    """The tool names a caller with these scopes may list and call, in a fixed order."""
    names: list[str] = []
    for scope in (SCOPE_PUBLIC, SCOPE_STAFF):
        if scope in scopes:
            names.extend(n for n in _TOOLS_BY_SCOPE[scope] if n not in names)
    return names


class Jwks:
    """The issuer's signing keys, fetched when a key id is not known and at most every `cooldown`
    seconds, so that a stream of tokens with made-up key ids cannot become a stream of fetches."""

    def __init__(self, url: str, http: httpx2.AsyncClient, cooldown: float = 30.0):
        self._url = url
        self._http = http
        self._cooldown = cooldown
        self._keys: dict[str, jwt.PyJWK] = {}
        self._fetched_at = float("-inf")

    async def key(self, kid: str) -> jwt.PyJWK | None:
        if kid not in self._keys and time.monotonic() - self._fetched_at >= self._cooldown:
            await self._fetch()
        return self._keys.get(kid)

    async def _fetch(self) -> None:
        self._fetched_at = time.monotonic()
        try:
            response = await self._http.get(self._url)
            response.raise_for_status()
            keys = response.json().get("keys", [])
        except (httpx2.HTTPError, ValueError, AttributeError):
            return
        found: dict[str, jwt.PyJWK] = {}
        for raw in keys if isinstance(keys, list) else []:
            try:
                key = jwt.PyJWK(raw)
            except jwt.PyJWTError:
                continue
            if key.key_id:
                found[key.key_id] = key
        if found:
            self._keys = found


def _scopes(claims: dict[str, Any]) -> list[str]:
    """`scope` as a space-separated string (RFC 9068) or as a list, which Spring issues."""
    raw = claims.get("scope", claims.get("scp"))
    if isinstance(raw, str):
        return raw.split()
    if isinstance(raw, list):
        return [s for s in raw if isinstance(s, str)]
    return []


class JwtVerifier:
    """The SDK's `TokenVerifier`: returns the caller's access, or None for any token that is not
    a valid one issued for the door. None becomes a 401; the reason is never sent back."""

    def __init__(self, *, issuer: str, audience: str, jwks: Jwks, leeway: float = 5.0):
        self._issuer = issuer
        self._audience = audience
        self._jwks = jwks
        self._leeway = leeway

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError:
            return None
        kid = header.get("kid")
        if header.get("alg") != "RS256" or not isinstance(kid, str):
            return None
        key = await self._jwks.key(kid)
        if key is None:
            return None
        try:
            claims = jwt.decode(
                token, key.key, algorithms=["RS256"], issuer=self._issuer, audience=self._audience,
                leeway=self._leeway, options={"require": ["exp", "iss", "aud"]},
            )
        except jwt.PyJWTError:
            return None
        client = claims.get("client_id") or claims.get("azp") or claims.get("sub")
        if not isinstance(client, str) or not client:
            return None
        return AccessToken(
            token=token, client_id=client, scopes=_scopes(claims), expires_at=int(claims["exp"]),
            subject=claims.get("sub") if isinstance(claims.get("sub"), str) else None,
            claims={"iss": claims["iss"]},
        )
