"""The MCP server and its HTTP app (FR-R-07 to FR-R-13).

Built from the SDK's public pieces and not from `Server.streamable_http_app()`, so that the
revision gate can sit after authentication and before the SDK's session manager. Why a gate is
needed at all is in NOTES.md: the SDK serves older callers by default and has no setting to stop.
"""
import contextlib
import json
import time
from collections.abc import Awaitable, Callable
from importlib.metadata import version as package_version
from typing import Any

import httpx2
import mcp_types as types
from mcp.server.auth.middleware.auth_context import AuthContextMiddleware, get_access_token
from mcp.server.auth.middleware.bearer_auth import BearerAuthBackend, RequireAuthMiddleware
from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel.server import Server
from mcp.server.streamable_http_manager import StreamableHTTPASGIApp, StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.exceptions import MCPError
from mcp.shared.inbound import ERROR_CODE_HTTP_STATUS, unsupported_protocol_version_rejection
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.types import ASGIApp, Receive, Scope, Send

from tools_door import PROTOCOL_REVISION, context, log
from tools_door.auth import Jwks, JwtVerifier, tools_for
from tools_door.facts import DoorToken, Facts, FactsError
from tools_door.settings import Settings
from tools_door.tools import lookup_fee
from tools_door.version import served_commit

# The tools the door has, by name. A caller is served the ones its scopes name (auth.tools_for).
_TOOLS: dict[str, types.Tool] = {
    lookup_fee.NAME: types.Tool(
        name=lookup_fee.NAME,
        description=lookup_fee.DESCRIPTION,
        input_schema=lookup_fee.INPUT_SCHEMA,
        output_schema=lookup_fee.OUTPUT_SCHEMA,
    ),
}

_MAX_REFUSED_BODY = 64 * 1024


class RevisionGate:
    """Refuses everything that is not revision 2026-07-28, and says which revision is spoken.

    The SDK routes on the `MCP-Protocol-Version` header: absent, or a handshake-era value, goes
    to its legacy path, which would open a session. The gate decides on the same header, before
    the SDK sees the request. A request that names the modern revision is passed on untouched,
    and the SDK validates the rest.
    """

    def __init__(self, app: ASGIApp):
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        header = next((v.decode("latin-1") for k, v in scope["headers"] if k == b"mcp-protocol-version"), None)
        if header == PROTOCOL_REVISION:
            await self._app(scope, receive, send)
            return
        request_id, body_version = await _id_and_version(scope, receive)
        requested = header or body_version or "none"
        rejection = unsupported_protocol_version_rejection(requested, [PROTOCOL_REVISION])
        assert rejection is not None
        error = {"code": rejection.code, "data": rejection.data,
                 "message": f"{rejection.message}: this server speaks {PROTOCOL_REVISION} only"}
        await JSONResponse({"jsonrpc": "2.0", "id": request_id, "error": error},
                           status_code=ERROR_CODE_HTTP_STATUS[rejection.code])(scope, receive, send)


async def _id_and_version(scope: Scope, receive: Receive) -> tuple[Any, str | None]:
    """The JSON-RPC id of a request being refused, and the version an `initialize` asked for, so
    that the refusal can answer the request it is refusing. A body that cannot be read gives
    (None, None); nothing from it is kept."""
    if scope["method"] != "POST":
        return None, None
    body = b""
    while len(body) <= _MAX_REFUSED_BODY:
        message = await receive()
        if message["type"] != "http.request":
            break
        body += message.get("body", b"")
        if not message.get("more_body", False):
            break
    try:
        decoded = json.loads(body) if len(body) <= _MAX_REFUSED_BODY else None
    except (ValueError, RecursionError):
        decoded = None
    if not isinstance(decoded, dict):
        return None, None
    request_id = decoded.get("id")
    if isinstance(request_id, bool) or not isinstance(request_id, (str, int)):
        request_id = None
    params = decoded.get("params")
    asked = params.get("protocolVersion") if isinstance(params, dict) else None
    return request_id, asked if isinstance(asked, str) and len(asked) <= 32 else None


def _error_result(code: str) -> types.CallToolResult:
    """A tool execution error: a code, and nothing else. No figure can be in it."""
    body = {"error": {"code": code}}
    return types.CallToolResult(content=[types.TextContent(type="text", text=json.dumps(body))],
                                structured_content=body, is_error=True)


def build_server(settings: Settings, facts: Facts) -> Server[Any]:
    async def on_list_tools(ctx: ServerRequestContext[Any], params: types.PaginatedRequestParams | None
                            ) -> types.ListToolsResult:
        token = get_access_token()
        names = tools_for(token.scopes) if token else []
        # Set explicitly: a list filtered by the caller's scopes must never be shared (§4.2).
        return types.ListToolsResult(tools=[_TOOLS[name] for name in names], ttl_ms=0, cache_scope="private")

    async def on_call_tool(ctx: ServerRequestContext[Any], params: types.CallToolRequestParams
                           ) -> types.CallToolResult:
        started = time.monotonic()
        headers = ctx.request.headers if ctx.request is not None else {}
        correlation = log.correlation_id(headers.get("x-correlation-id"))
        token = get_access_token()
        scopes = token.scopes if token else []

        # A tool outside the caller's scopes is refused as well as hidden.
        if params.name not in tools_for(scopes) or params.name not in _TOOLS:
            log.refused(correlation=correlation, tool=params.name, reason="tool_not_allowed")
            raise MCPError(types.INVALID_PARAMS, "Unknown tool")
        try:
            turn = context.read(ctx.meta, scopes, settings.default_country)
        except context.ContextRefused as refusal:
            log.refused(correlation=correlation, tool=params.name, reason=refusal.reason)
            message = ("audience 'staff' needs the tools.staff scope" if refusal.reason == "staff_needs_scope"
                       else "the request's context is not valid")
            raise MCPError(types.INVALID_REQUEST, message, {"reason": refusal.reason}) from None
        try:
            query = lookup_fee.to_query(params.arguments, turn.audience)
        except lookup_fee.BadArguments as bad:
            log.refused(correlation=correlation, tool=params.name, reason="bad_arguments")
            raise MCPError(types.INVALID_PARAMS, str(bad)) from None

        try:
            answer = await facts.fees(query, correlation=correlation)
        except FactsError as failure:
            log.tool_call(correlation=correlation, tool=params.name, outcome=None, error=failure.code,
                          rows=[], ms=int((time.monotonic() - started) * 1000))
            return _error_result(failure.code)

        log.tool_call(correlation=correlation, tool=params.name, outcome=answer.get("outcome"), error=None,
                      rows=log.row_ids(answer), ms=int((time.monotonic() - started) * 1000))
        # Unchanged: the typed outcome as structuredContent, and the same JSON as text (FR-R-13).
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=json.dumps(answer, ensure_ascii=False))],
            structured_content=answer,
        )

    server: Server[Any] = Server(
        "mula-tool-door",
        version=package_version("mcp"),
        on_list_tools=on_list_tools,
        on_call_tool=on_call_tool,
        # Header validation asks for a tool's schema before the handler runs. Answering from the
        # table avoids running the listing twice for every call.
        get_tool_input_schema=lambda name: _TOOLS[name].input_schema if name in _TOOLS else None,
    )
    # The SDK adds an OpenTelemetry middleware by default. No exporter is installed and none is
    # wanted: nothing leaves the machine.
    server.middleware.clear()
    return server


def build_app(settings: Settings, *, auth_http: httpx2.AsyncClient, facts_http: httpx2.AsyncClient,
              on_shutdown: Callable[[], Awaitable[None]] | None = None) -> Starlette:
    verifier = JwtVerifier(issuer=settings.issuer, audience=settings.audience,
                           jwks=Jwks(settings.jwks_url, auth_http))
    door_token = DoorToken(token_url=settings.token_url, client_id=settings.client_id,
                           client_secret=settings.client_secret, scope=settings.facts_scope, http=auth_http)
    facts = Facts(base_url=settings.facts_url, token=door_token, http=facts_http)
    server = build_server(settings, facts)

    manager = StreamableHTTPSessionManager(
        app=server,
        json_response=True,    # one JSON answer a request; the door emits no notifications
        stateless=True,        # no session on any path; the gate keeps callers off the legacy one
        security_settings=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=list(settings.allowed_hosts),
            allowed_origins=list(settings.allowed_origins),
        ),
    )
    commit, dirty = served_commit()

    async def health(request: Request) -> JSONResponse:
        """What is being served. Unauthenticated, so no secret and no token."""
        return JSONResponse({"ok": True, "service": "tools", "commit": commit, "dirty": dirty,
                             "mcp": package_version("mcp"), "settings": settings.public()})

    @contextlib.asynccontextmanager
    async def lifespan(app: Starlette):
        async with manager.run():
            try:
                yield
            finally:
                if on_shutdown is not None:
                    await on_shutdown()

    # No scope is required here: scopes decide the tool list, in the handlers.
    mcp_endpoint = RequireAuthMiddleware(RevisionGate(StreamableHTTPASGIApp(manager)), required_scopes=[])
    return Starlette(
        routes=[Route("/mcp", endpoint=mcp_endpoint), Route("/health", health, methods=["GET"])],
        middleware=[Middleware(AuthenticationMiddleware, backend=BearerAuthBackend(verifier)),
                    Middleware(AuthContextMiddleware)],
        lifespan=lifespan,
    )
