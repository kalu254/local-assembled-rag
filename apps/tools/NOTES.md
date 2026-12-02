# The MCP Python SDK, as the tool door uses it

R-020. Written on 2 December 2026, before any code, from three sources:

- **The documentation**, <https://py.sdk.modelcontextprotocol.io/>, read that day.
- **The installed package**, `mcp` 2.3.0 with `mcp-types` 2.3.0. File paths below are inside it.
- **A scratch run** of a server and a client in one process. It is not committed. What it showed is
  marked *run*; anything else is *read*.

The documentation and the source agree on every point below. Where the documentation is silent,
the source is named.

## What differs from what the contract assumes

1. **The SDK serves older callers by default, and has no setting to stop.** The contract's §4.1 has
   the door speak revision 2026-07-28 only. The documentation says of `streamable_http_app()` that
   it "serves both", and: "There is no `legacy=` option, no version allowlist, no way to reject or
   disable an era" ([legacy clients](https://py.sdk.modelcontextprotocol.io/run/legacy-clients/)).
   *Run:* an `initialize` request for 2025-11-25 was answered `200` with a handshake result.
   **So the door refuses older callers itself**, as the plan says it must: a gate in front of the
   SDK's session manager answers anything that is not 2026-07-28 with the SDK's own
   `UnsupportedProtocolVersionError` (`-32022`, HTTP 400), whose `data.supported` names the
   revision. The SDK's routing is `mcp/server/streamable_http_manager.py`, `_handle_request`: a
   request whose `MCP-Protocol-Version` header is absent or a handshake-era value goes to the
   legacy path. The gate decides on the same header.
2. **The SDK does not check a token's audience, and does not say what it must be.** See *The
   audience* below. This is the answer the contract's §10.1 waits on.
3. **The context's country has nowhere to go yet.** The door reads `country` from the context key
   and defaults it, as §4.3 says. The facts API's `country` parameter is the customer's words, so
   the context's country is not passed in it. At M1b the door passes `audience` only.

Nothing else in the contract's §4 was found that the SDK cannot do.

## Restricting the server to revision 2026-07-28

- Revisions are listed in `mcp_types/version.py`: `HANDSHAKE_PROTOCOL_VERSIONS` (four, up to
  2025-11-25) and `MODERN_PROTOCOL_VERSIONS = ("2026-07-28",)`.
- A 2026-07-28 request is one self-contained POST: no handshake, no `Mcp-Session-Id`
  (`mcp/server/_streamable_http_modern.py`). The modern path never creates a session, whatever
  `stateless_http` is set to; that flag is for the legacy path only.
- The modern path already rejects a modern-shaped request for a version it does not serve, with
  `unsupported_protocol_version_rejection` in `mcp/shared/inbound.py`. The door's gate reuses that
  function, so both refusals read the same.
- `server/discover` is answered by the SDK with `supportedVersions: ["2026-07-28"]`
  (`Server._handle_discover`). *Run.*
- Docs: [protocol versions](https://py.sdk.modelcontextprotocol.io/protocol-versions/).

## A tool list per caller

- The low-level server takes its handlers as constructor arguments: `Server(name,
  on_list_tools=..., on_call_tool=...)`
  ([low-level server](https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/)).
- `on_list_tools` runs once per request, with the request's credentials available, so it can
  return a different list to each caller. *Run:* the handler saw the caller's scopes.
- The caller's token is `get_access_token()` from `mcp.server.auth.middleware.auth_context`, or
  `ctx.request.user` on the Starlette request. It is an `AccessToken`: `client_id`, `scopes`,
  `expires_at`, `resource`, `claims`.
- Hiding a tool from the list does not refuse a call to it. `on_call_tool` must check the scopes
  again, and the door does.

## `cacheScope`

- `ListToolsResult` carries `ttl_ms` and `cache_scope`, sent as `ttlMs` and `cacheScope`. The
  SDK's defaults are `0` and `"private"` (`CacheableResult` in `mcp_types/_types.py`).
- The door sets both explicitly on the result it returns, so the default changing in a later
  release cannot make a filtered list shareable.
- A server-wide default is `Server(cache_hints={"tools/list": CacheHint(ttl_ms=..., scope=...)})`;
  a field the handler sets wins ([caching](https://py.sdk.modelcontextprotocol.io/client/caching/)).
- *Run:* the client received `cache_scope == "private"` and `ttl_ms == 0`.

## Reading `_meta` in a handler

- `ctx.meta` is the request's inbound `_meta`, a mapping. Our key arrives beside the SDK's own
  `io.modelcontextprotocol/*` keys. *Run:* `ctx.meta["com.kalu.mula/context"]` held what the client
  sent.
- `ctx.request` is the Starlette `Request`: headers, and `user` when authenticated
  (`ServerRequestContext` in `mcp/server/context.py`). The documentation names `ctx.headers`
  ([context](https://py.sdk.modelcontextprotocol.io/handlers/context/)); `ctx.request` is in the
  source only.
- `_meta` is not part of the tool's `inputSchema`, so the model never sees it.

## Verifying a bearer token

- The SDK supplies the plumbing and no verifier. `TokenVerifier` is a protocol with one method,
  `async verify_token(token) -> AccessToken | None` (`mcp/server/auth/provider.py`). Signature,
  issuer and audience are ours to check; the door uses PyJWT, which the SDK already depends on.
- `BearerAuthBackend` calls the verifier and also refuses a token whose `expires_at` has passed.
  `RequireAuthMiddleware` answers `401` with `WWW-Authenticate: Bearer error="invalid_token"` when
  there is no valid token, and `403` when a required scope is missing
  (`mcp/server/auth/middleware/bearer_auth.py`). *Run:* no token gave `401`.
- The door requires no scope at that layer. Scopes decide the tool list, so a caller with a valid
  token and no tool scope gets an empty list, not a `403`.
- The door builds its Starlette app from these public classes itself, instead of calling
  `Server.streamable_http_app()`, so that the revision gate sits after authentication and before
  the session manager.
- Docs: [authorization](https://py.sdk.modelcontextprotocol.io/run/authorization/).

## The audience

**The SDK expects nothing in particular. The choice is ours, and a name works.**

- The SDK has one optional check of its own: `AuthSettings.validate_token_resource=True` makes
  `BearerAuthBackend` refuse a token unless `AccessToken.resource` equals
  `AuthSettings.resource_server_url`, compared as URLs. That check can only pass with a URL.
- It is off unless asked for, and the documentation says to set it to `False` "if your
  TokenVerifier validates the token's audience itself". The door's verifier does: it passes the
  expected audience to PyJWT, which accepts `aud` as a string or a list.
- So the door's audience can be a service name in the house style, such as `tool-door`, or the
  door's URL. With a name, the SDK's own check stays off and ours is the check.
- One thing leans towards a URL, and only on the client side. The SDK's
  `ClientCredentialsOAuthProvider` adds `resource=<the MCP server's URL>` to its token request
  (`mcp/client/auth/extensions/client_credentials.py`). An authorization server that binds `aud`
  to that parameter would issue a URL audience. The bank's `auth-service` sets the audience from
  its own configuration, so this does not decide it. The host can also fetch its token itself and
  pass it as a header, which is what the door's tests do.
- The door takes the value from `TOOLS_AUDIENCE` and holds no default for it.

## Headers

- A 2026-07-28 client sends `MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` on `tools/call`.
  The server refuses a request whose headers disagree with its body (`classify_inbound_request`,
  `-32020`). *Run:* a call carried `mcp-method: tools/call` and `mcp-name: lookup_fee`.
- A parameter is mirrored into an `Mcp-Param-*` header only if the tool's schema marks it with
  `x-mcp-header`
  ([header parameters](https://py.sdk.modelcontextprotocol.io/advanced/header-parameters/)). The
  door marks none, and a test reads the schema to make sure.
- `Origin` and `Host` are validated by `TransportSecuritySettings`
  (`mcp/server/transport_security.py`). A request with no `Origin` passes, since only browsers
  send one. *Run:* an unlisted origin gave `403`.
  Docs: [deploy](https://py.sdk.modelcontextprotocol.io/run/deploy/).

## Results

- `CallToolResult(content=[TextContent(...)], structured_content=...)`. The door returns the facts
  API's answer as `structured_content` and the same JSON as text.
- `Tool(output_schema=...)` declares the structured result. The client validates a result against
  it, except when `is_error` is true.
- An upstream failure is `CallToolResult(is_error=True, ...)`, which the SDK's own guidance
  prefers for errors that originate in the tool. A call the caller may not make is a protocol
  error, raised as `MCPError`.

## On the client

- `Client(transport, mode="2026-07-28")` pins the revision: "A pin sends nothing. No probe, no
  handshake." `mode="auto"`, the default, probes `server/discover` and falls back to the handshake.
- `await client.call_tool(name, arguments, meta={...})` sends `_meta`. The parameter is in the
  source (`mcp/client/client.py`); the documentation mentions it only in passing. *Run.*
- Headers and credentials go on an `httpx2.AsyncClient` passed as
  `streamable_http_client(url, http_client=...)`
  ([transports](https://py.sdk.modelcontextprotocol.io/client/transports/)).
- Client credentials: `ClientCredentialsOAuthProvider(server_url, storage, client_id,
  client_secret, scope=..., issuer=...)`
  ([OAuth clients](https://py.sdk.modelcontextprotocol.io/client/oauth-clients/)). It discovers
  the authorization server from the MCP server's protected-resource metadata. The door publishes
  none at M1b, so a host using this provider needs that route added, or fetches its token itself.
  That is a decision for the host's phase.

## Dependencies the SDK brings

- **`httpx2`, not `httpx`.** The SDK's client requires an `httpx2.AsyncClient`. The door uses
  `httpx2` for its own calls as well, so that the app has one HTTP library. The plan says `httpx`.
- **`opentelemetry-api`.** The server adds an `OpenTelemetryMiddleware` by default, which does
  nothing until an exporter is installed. None is, and a test checks that no exporter package can
  be imported. The door removes the middleware as well.
- `PyJWT` with `cryptography`, `starlette`, `uvicorn`, `pydantic`, `jsonschema`.

## One thing the SDK does not cover

`httpx2` logs each request's URL at INFO. The facts API takes the customer's words in the query
string, so that line would be the question. The door's `log.py` silences those loggers, and the
log test fails if an argument reaches any logger.
