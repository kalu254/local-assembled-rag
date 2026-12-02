"""The turn's context: read from the request's `_meta`, never from an argument (FR-R-10, §4.3).

The host sends it under one key. An outside assistant sends nothing, and gets the defaults.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from tools_door.auth import SCOPE_STAFF

CONTEXT_KEY = "com.kalu.mula/context"
AUDIENCES = ("customer", "staff")


class ContextRefused(Exception):
    """The context cannot be honoured for this caller. `reason` is a code, safe to log."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class TurnContext:
    audience: str
    channel: str | None
    country: str


def read(meta: Mapping[str, Any] | None, scopes: list[str], default_country: str) -> TurnContext:
    raw = (meta or {}).get(CONTEXT_KEY)
    if raw is None:
        return TurnContext(audience="customer", channel=None, country=default_country)
    if not isinstance(raw, Mapping):
        raise ContextRefused("context_malformed")
    audience = raw.get("audience", "customer")
    if audience not in AUDIENCES:
        raise ContextRefused("audience_unknown")
    if audience == "staff" and SCOPE_STAFF not in scopes:
        raise ContextRefused("staff_needs_scope")
    channel = raw.get("channel")
    country = raw.get("country", default_country)
    if (channel is not None and not isinstance(channel, str)) or not isinstance(country, str):
        raise ContextRefused("context_malformed")
    return TurnContext(audience=audience, channel=channel, country=country)
