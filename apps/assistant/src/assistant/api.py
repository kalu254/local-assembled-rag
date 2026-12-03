"""`POST /v1/assist/turns` (FR-R-15, contract §5) and `/health` (FR-R-02).

The caller is a service, `experience-service`, presenting a static token, as it does to the
knowledge service today (contract §9). The answer is NDJSON, one object a line: `block` lines,
then `sources` if there are any, then `completed`. The first version sends no `prose` line
(contract §11.26). A failure is one `failed` line whose reason is a code and never the question.
"""
import json
import secrets
from importlib.metadata import version as package_version
from typing import Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route

from assistant import PROTOCOL_REVISION, log
from assistant.door import Door
from assistant.loop import run_turn
from assistant.model import Model
from assistant.settings import Settings
from assistant.skill import UnknownProfile, load_profile
from assistant.version import served_commit

_MAX_BODY = 256 * 1024
_MAX_MESSAGE = 4000
PROFILES = ("customer-app",)


def _refuse(status: int, code: str, correlation: str) -> JSONResponse:
    log.refused_request(correlation=correlation, reason=code)
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    # A code and nothing from the request: a refusal never echoes what was sent.
    return JSONResponse({"code": code}, status_code=status, headers=headers)


def _messages(body: Any) -> list[dict[str, str]] | None:
    """The conversation, if it is well formed: user and assistant messages, the last a user's."""
    messages = body.get("messages") if isinstance(body, dict) else None
    if not isinstance(messages, list) or not messages or len(messages) > 200:
        return None
    clean = []
    for message in messages:
        if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
            return None
        content = message.get("content")
        if not isinstance(content, str) or len(content) > _MAX_MESSAGE:
            return None
        clean.append({"role": message["role"], "content": content})
    if clean[-1]["role"] != "user" or not clean[-1]["content"].strip():
        return None
    return clean


def build_app(settings: Settings, *, model: Model, door: Door, lifespan=None) -> Starlette:
    commit, dirty = served_commit()
    profiles = {name: load_profile(name) for name in PROFILES}

    async def health(request: Request) -> JSONResponse:
        """What is being served. Unauthenticated, so no secret and no token."""
        return JSONResponse({
            "ok": True, "service": "assistant", "commit": commit, "dirty": dirty,
            "mcp": package_version("mcp"), "protocol_revision": PROTOCOL_REVISION,
            "settings": settings.public(),
            "profiles": {name: {"version": p.version, "digest": p.digest, "audience": p.audience,
                                "skills": {s.name: s.version for s in p.skills}} for name, p in profiles.items()},
        })

    async def turns(request: Request):
        correlation = log.correlation_id(request.headers.get("x-correlation-id"))
        supplied = request.headers.get("authorization", "")
        token = supplied[7:] if supplied.lower().startswith("bearer ") else ""
        if not secrets.compare_digest(token.encode(), settings.api_token.encode()):
            return _refuse(401, "unauthorized", correlation)
        raw = await request.body()
        if len(raw) > _MAX_BODY:
            return _refuse(413, "too_large", correlation)
        try:
            body = json.loads(raw)
        except (ValueError, RecursionError):
            return _refuse(400, "invalid_json", correlation)
        messages = _messages(body)
        if messages is None:
            return _refuse(400, "invalid_messages", correlation)
        name = body.get("profile")
        try:
            profile = load_profile(name) if isinstance(name, str) and name in profiles else None
        except UnknownProfile:
            profile = None
        if profile is None:
            return _refuse(400, "unknown_profile", correlation)
        context = body.get("context", {})
        country = context.get("country") if isinstance(context, dict) else None
        if context is not None and not isinstance(context, dict) or (country is not None and (
                not isinstance(country, str) or not country.isalpha() or len(country) > 3)):
            return _refuse(400, "invalid_context", correlation)

        async def lines():
            events: list[dict[str, Any]] = []
            try:
                async for event in run_turn(messages, profile=profile, country=country, model=model, door=door,
                                            settings=settings, correlation=correlation):
                    events.append(event)
                    yield json.dumps(event, ensure_ascii=False) + "\n"
            except Exception:   # the customer's words must not reach a traceback in a log
                failed = {"type": "failed", "reason": "internal"}
                events.append(failed)
                yield json.dumps(failed) + "\n"
            finally:
                log.turn(correlation=correlation, profile=profile.name, events=events)

        return StreamingResponse(lines(), media_type="application/x-ndjson")

    return Starlette(routes=[Route("/v1/assist/turns", turns, methods=["POST"]),
                             Route("/health", health, methods=["GET"])], lifespan=lifespan)
